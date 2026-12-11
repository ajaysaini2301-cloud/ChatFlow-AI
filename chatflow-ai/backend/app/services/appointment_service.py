# backend/app/services/appointment_service.py

import logging
import re
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.db import get_db_connection
 
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------
# CLINIC SETTINGS (abhi constants, baad me business_settings se aayenge)
# ---------------------------------------------------------------
OPEN_TIME = time(10, 0)
LAST_SLOT = time(17, 30)
SLOT_MINUTES = 30
CLOSED_WEEKDAYS = {6}          # 6 = Sunday
MAX_DAYS_AHEAD = 60
SESSION_TIMEOUT_HOURS = 6

MENU_WORDS = {"hi", "hello", "hey", "hii", "namaste", "menu", "start"}
CANCEL_WORDS = {"cancel", "stop", "exit", "quit"}
YES_WORDS = {"yes", "y", "haan", "han", "ha", "ok", "okay", "confirm", "1"}
NO_WORDS = {"no", "n", "nahi", "nahin", "na", "2"}

MENU_REPLY = (
    "Namaste! Main appointment booking me madad kar sakta hoon.\n\n"
    "1. Appointment book karein\n"
    "2. Meri appointment dekhein\n"
    "3. Appointment cancel karein\n\n"
    "Number ya apna sawal likhein."
)


# ---------------------------------------------------------------
# 1. ENTRY POINT (whatsapp_service yahi call karta hai)
# ---------------------------------------------------------------

def handle_message(ctx: dict, text: str) -> str:
    text = text.strip()
    low = text.lower()

    with get_db_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            tz = _get_timezone(cur, ctx["business_id"])
            session = _get_active_session(cur, ctx)

            if session:
                if low in CANCEL_WORDS:
                    _close_session(cur, session["id"], "cancelled")
                    return "Booking cancel kar di gayi. Dobara shuru karne ke liye 'menu' likhein."
                if low in MENU_WORDS:
                    _close_session(cur, session["id"], "cancelled")
                    return MENU_REPLY
                return _handle_step(conn, cur, ctx, session, text, tz)

            return _handle_idle(cur, ctx, low, tz)


# ---------------------------------------------------------------
# 2. IDLE (koi booking chal nahi rahi)
# ---------------------------------------------------------------

def _handle_idle(cur, ctx: dict, low: str, tz: ZoneInfo) -> str:
    if low == "3" or "cancel" in low or "radd" in low:
        return _cancel_upcoming(cur, ctx, tz)

    if low == "2" or "meri" in low or "my " in low or "status" in low:
        return _show_upcoming(cur, ctx, tz)

    if low == "1" or "book" in low or "appointment" in low or "milna" in low:
        _start_session(cur, ctx)
        return "Zaroor! Pehle aapka poora naam bataiye."

    return MENU_REPLY


# ---------------------------------------------------------------
# 3. BOOKING STEPS
# ---------------------------------------------------------------

def _handle_step(conn, cur, ctx, session, text: str, tz: ZoneInfo) -> str:
    step = session["step"]
    data = session["data"] or {}

    if step == "ask_name":
        return _step_name(cur, session, data, text)
    if step == "ask_date":
        return _step_date(cur, ctx, session, data, text, tz)
    if step == "ask_time":
        return _step_time(cur, ctx, session, data, text, tz)
    if step == "confirm":
        return _step_confirm(conn, cur, ctx, session, data, text)

    _close_session(cur, session["id"], "cancelled")
    return MENU_REPLY


def _step_name(cur, session, data, text: str) -> str:
    if len(text) < 2 or len(text) > 100 or not re.search(r"[^\W\d_]", text):
        return "Kripya apna sahi naam likhein."

    data["name"] = text.title()
    _set_session(cur, session["id"], "ask_date", data)
    return (
        f"Thanks {data['name']}! Appointment kis date ko chahiye?\n"
        "Jaise: aaj, kal, ya 05/11/2026"
    )


def _step_date(cur, ctx, session, data, text: str, tz: ZoneInfo) -> str:
    today = datetime.now(tz).date()
    day = _parse_date(text, today)

    if day is None:
        return "Date samajh nahi aayi. Kripya aise likhein: aaj, kal, ya 05/11/2026"
    if day < today:
        return "Ye date nikal chuki hai. Kripya aaj ya aage ki date batayein."
    if day > today + timedelta(days=MAX_DAYS_AHEAD):
        return f"Hum sirf agle {MAX_DAYS_AHEAD} din tak ki booking lete hain. Koi aur date batayein."
    if day.weekday() in CLOSED_WEEKDAYS:
        return "Us din clinic band rehta hai. Kripya koi aur date batayein."

    free = _free_slots(cur, ctx["business_id"], day, tz)
    if not free:
        return "Us din ke saare slots full hain. Kripya koi aur date batayein."

    data["date"] = day.isoformat()
    _set_session(cur, session["id"], "ask_time", data)
    return (
        f"{_fmt_date(day)} ke khali slots:\n"
        f"{', '.join(_fmt_time(t) for t in free)}\n\n"
        "Aapko kaunsa time chahiye? Jaise: 11:30 AM"
    )


def _step_time(cur, ctx, session, data, text: str, tz: ZoneInfo) -> str:
    day = date.fromisoformat(data["date"])
    slot = _parse_time(text)

    if slot is None:
        return "Time samajh nahi aaya. Kripya aise likhein: 11:30 AM ya 16:00"

    free = _free_slots(cur, ctx["business_id"], day, tz)
    if slot not in free:
        if not free:
            _set_session(cur, session["id"], "ask_date", data)
            return "Us din ke saare slots full ho gaye. Kripya koi aur date batayein."
        return (
            "Ye slot available nahi hai. Khali slots:\n"
            f"{', '.join(_fmt_time(t) for t in free)}"
        )

    data["time"] = slot.strftime("%H:%M")
    _set_session(cur, session["id"], "confirm", data)
    return (
        "Kripya confirm karein:\n\n"
        f"Naam: {data['name']}\n"
        f"Date: {_fmt_date(day)}\n"
        f"Time: {_fmt_time(slot)}\n\n"
        "Confirm karne ke liye 'Yes', cancel ke liye 'No' likhein."
    )


def _step_confirm(conn, cur, ctx, session, data, text: str) -> str:
    low = text.lower()

    if low in NO_WORDS:
        _close_session(cur, session["id"], "cancelled")
        return "Theek hai, booking nahi ki gayi. Dobara shuru karne ke liye 'menu' likhein."

    if low not in YES_WORDS:
        return "Kripya 'Yes' ya 'No' likhein."

    day = date.fromisoformat(data["date"])
    slot = time.fromisoformat(data["time"])

    try:
        # Savepoint: unique violation aaye to poora transaction kharab na ho
        with conn.transaction():
            cur.execute(
                """
                INSERT INTO appointments (
                    business_id, contact_id, patient_name,
                    appointment_date, appointment_time
                )
                VALUES (%s, %s, %s, %s, %s)
                """,
                (ctx["business_id"], ctx["contact_id"], data["name"], day, slot),
            )
    except UniqueViolation:
        # Confirm karne se pehle kisi aur ne ye slot le liya
        data.pop("time", None)
        _set_session(cur, session["id"], "ask_time", data)
        return "Sorry, ye slot abhi kisi aur ne book kar liya. Kripya dusra time batayein."

    _close_session(cur, session["id"], "completed")
    return (
        "Aapki appointment confirm ho gayi!\n\n"
        f"Naam: {data['name']}\n"
        f"Date: {_fmt_date(day)}\n"
        f"Time: {_fmt_time(slot)}\n\n"
        "Cancel karne ke liye 'cancel' likhein."
    )


# ---------------------------------------------------------------
# 4. VIEW / CANCEL APPOINTMENT
# ---------------------------------------------------------------

def _upcoming_query(cur, ctx, tz: ZoneInfo):
    now = datetime.now(tz)
    cur.execute(
        """
        SELECT id, patient_name, appointment_date, appointment_time
        FROM appointments
        WHERE business_id = %s
          AND contact_id = %s
          AND status = 'booked'
          AND (appointment_date, appointment_time) >= (%s, %s)
        ORDER BY appointment_date, appointment_time
        LIMIT 1
        """,
        (ctx["business_id"], ctx["contact_id"], now.date(), now.time()),
    )
    return cur.fetchone()


def _show_upcoming(cur, ctx, tz: ZoneInfo) -> str:
    appt = _upcoming_query(cur, ctx, tz)
    if not appt:
        return "Aapki koi upcoming appointment nahi hai. Book karne ke liye '1' likhein."
    return (
        "Aapki agli appointment:\n\n"
        f"Naam: {appt['patient_name']}\n"
        f"Date: {_fmt_date(appt['appointment_date'])}\n"
        f"Time: {_fmt_time(appt['appointment_time'])}"
    )


def _cancel_upcoming(cur, ctx, tz: ZoneInfo) -> str:
    appt = _upcoming_query(cur, ctx, tz)
    if not appt:
        return "Aapki koi upcoming appointment nahi hai."

    cur.execute(
        "UPDATE appointments SET status = 'cancelled', updated_at = NOW() WHERE id = %s",
        (appt["id"],),
    )
    return (
        "Aapki appointment cancel kar di gayi:\n"
        f"{_fmt_date(appt['appointment_date'])}, {_fmt_time(appt['appointment_time'])}\n\n"
        "Nayi booking ke liye 'menu' likhein."
    )


# ---------------------------------------------------------------
# 5. SESSION HELPERS
# ---------------------------------------------------------------

def _get_active_session(cur, ctx) -> dict | None:
    cur.execute(
        """
        SELECT id, step, data, updated_at
        FROM booking_sessions
        WHERE contact_id = %s AND status = 'active'
        """,
        (ctx["contact_id"],),
    )
    session = cur.fetchone()
    if not session:
        return None

    age = datetime.now(timezone.utc) - session["updated_at"]
    if age > timedelta(hours=SESSION_TIMEOUT_HOURS):
        _close_session(cur, session["id"], "cancelled")
        return None

    return session


def _start_session(cur, ctx) -> None:
    cur.execute(
        """
        INSERT INTO booking_sessions (business_id, contact_id, step, data)
        VALUES (%s, %s, 'ask_name', '{}'::JSONB)
        ON CONFLICT (contact_id) WHERE status = 'active'
        DO UPDATE SET step = 'ask_name', data = '{}'::JSONB, updated_at = NOW()
        """,
        (ctx["business_id"], ctx["contact_id"]),
    )


def _set_session(cur, session_id, step: str, data: dict) -> None:
    cur.execute(
        "UPDATE booking_sessions SET step = %s, data = %s, updated_at = NOW() WHERE id = %s",
        (step, Jsonb(data), session_id),
    )


def _close_session(cur, session_id, status: str) -> None:
    cur.execute(
        "UPDATE booking_sessions SET status = %s, updated_at = NOW() WHERE id = %s",
        (status, session_id),
    )


# ---------------------------------------------------------------
# 6. SLOTS
# ---------------------------------------------------------------

def _free_slots(cur, business_id, day: date, tz: ZoneInfo) -> list[time]:
    """Us din ke khali slots (booked aur nikal chuke slots hata kar)."""
    cur.execute(
        """
        SELECT appointment_time FROM appointments
        WHERE business_id = %s AND appointment_date = %s AND status = 'booked'
        """,
        (business_id, day),
    )
    booked = {r["appointment_time"] for r in cur.fetchall()}

    now = datetime.now(tz)
    slots: list[time] = []
    current = datetime.combine(day, OPEN_TIME)
    last = datetime.combine(day, LAST_SLOT)

    while current <= last:
        t = current.time()
        is_past = day == now.date() and t <= now.time()
        if t not in booked and not is_past:
            slots.append(t)
        current += timedelta(minutes=SLOT_MINUTES)

    return slots


# ---------------------------------------------------------------
# 7. PARSING + FORMATTING
# ---------------------------------------------------------------

_DATE_FORMATS = [
    "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y-%m-%d",
    "%d/%m/%y", "%d-%m-%y",
    "%d %B %Y", "%d %b %Y",
]


def _parse_date(text: str, today: date) -> date | None:
    low = text.strip().lower()

    if low in ("today", "aaj"):
        return today
    if low in ("tomorrow", "kal"):
        return today + timedelta(days=1)
    if low in ("parso", "day after tomorrow"):
        return today + timedelta(days=2)

    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(low, fmt).date()
        except ValueError:
            continue
    return None


_TIME_RE = re.compile(r"^(\d{1,2})(?:[:.](\d{2}))?\s*(am|pm)?$")


def _parse_time(text: str) -> time | None:
    """
    '11 am', '11:30am', '16:00', '4 pm' sab chalenge.
    am/pm na ho aur ghanta 1-7 ho to pm maante hain (clinic 10 se 6 tak hai).
    """
    m = _TIME_RE.match(text.strip().lower().replace(" baje", ""))
    if not m:
        return None

    hour, minute, meridian = int(m.group(1)), int(m.group(2) or 0), m.group(3)

    if minute > 59:
        return None
 
    if meridian:
        if not 1 <= hour <= 12:
            return None
        if meridian == "pm" and hour != 12:
            hour += 12
        if meridian == "am" and hour == 12:
            hour = 0
    elif 1 <= hour <= 7:
        hour += 12

    if hour > 23:
        return None
    return time(hour, minute)


def _fmt_date(d: date) -> str:
    return d.strftime("%d %b %Y (%A)")


def _fmt_time(t: time) -> str:
    return t.strftime("%I:%M %p").lstrip("0")


def _get_timezone(cur, business_id) -> ZoneInfo:
    cur.execute(
        "SELECT timezone FROM business_settings WHERE business_id = %s",
        (business_id,),
    )
    row = cur.fetchone()
    try:
        return ZoneInfo(row["timezone"] if row else "Asia/Kolkata")
    except Exception:
        return ZoneInfo("Asia/Kolkata")