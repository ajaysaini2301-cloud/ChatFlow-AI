# backend/app/services/conversation_service.py

import logging

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.db import get_db_connection

logger = logging.getLogger(__name__)

# Status ka order: sent -> delivered -> read.
# Meta ke status webhooks aage-peeche aa sakte hain, isliye order check karte hain.
_STATUS_ORDER = ["queued", "sent", "delivered", "read"]


# ---------------------------------------------------------------
# INTERNAL HELPERS (ek hi cursor/transaction me chalte hain)
# ---------------------------------------------------------------

def _get_account(cur, phone_number_id: str) -> dict | None:
    """phone_number_id se WhatsApp account aur business dhundhta hai."""
    cur.execute(
        """
        SELECT wa.id AS whatsapp_account_id,
               wa.business_id,
               wa.bot_configuration_id
        FROM whatsapp_accounts wa
        JOIN businesses b ON b.id = wa.business_id
        WHERE wa.phone_number_id = %s
          AND wa.status = 'active'
          AND b.status = 'active'
        """,
        (phone_number_id,),
    )
    return cur.fetchone()


def _upsert_contact(cur, business_id, wa_id: str, name: str | None) -> dict:
    """Contact nahi hai to banata hai, hai to naam update karta hai."""
    cur.execute(
        """
        INSERT INTO contacts (business_id, wa_id, name)
        VALUES (%s, %s, %s)
        ON CONFLICT (business_id, wa_id) DO UPDATE
            SET name = COALESCE(EXCLUDED.name, contacts.name),
                updated_at = NOW()
        RETURNING id, status
        """,
        (business_id, wa_id, name),
    )
    return cur.fetchone()


_SELECT_OPEN_CONVERSATION = """
    SELECT id, status, bot_enabled
    FROM conversations
    WHERE whatsapp_account_id = %s
      AND contact_id = %s
      AND status IN ('open', 'handoff')
"""


def _get_or_create_conversation(cur, business_id, account_id, contact_id) -> dict:
    cur.execute(_SELECT_OPEN_CONVERSATION, (account_id, contact_id))
    row = cur.fetchone()
    if row:
        return row

    # ON CONFLICT partial unique index (uq_conversations_one_open) ke saath match hota hai.
    # Do webhook ek saath aaye to bhi sirf ek conversation banegi.
    cur.execute(
        """
        INSERT INTO conversations (business_id, whatsapp_account_id, contact_id)
        VALUES (%s, %s, %s)
        ON CONFLICT (whatsapp_account_id, contact_id)
            WHERE status IN ('open', 'handoff')
            DO NOTHING
        RETURNING id, status, bot_enabled
        """,
        (business_id, account_id, contact_id),
    )
    row = cur.fetchone()
    if row:
        return row

    cur.execute(_SELECT_OPEN_CONVERSATION, (account_id, contact_id))
    return cur.fetchone()


def _touch_conversation(cur, conversation_id) -> None:
    cur.execute(
        """
        UPDATE conversations
        SET last_message_at = NOW(), updated_at = NOW()
        WHERE id = %s
        """,
        (conversation_id,),
    )


# ---------------------------------------------------------------
# 1. INCOMING MESSAGE SAVE
# ---------------------------------------------------------------

def register_inbound_message(msg: dict) -> dict | None:
    """
    whatsapp_helpers.parse_webhook() ka ek message leta hai aur:
      1. business/account dhundhta hai
      2. contact + conversation get-or-create karta hai
      3. message save karta hai (duplicate ho to skip)

    Return:
      None            -> account nahi mila (is number ko hum handle nahi karte)
      {"duplicate": True}  -> ye message pehle process ho chuka hai
      {...context...} -> service ko reply banane ke liye zaroori data
    """
    with get_db_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            account = _get_account(cur, msg["phone_number_id"])
            if not account:
                logger.warning(
                    "No active account for phone_number_id=%s", msg["phone_number_id"]
                )
                return None

            business_id = account["business_id"]

            contact = _upsert_contact(
                cur, business_id, msg["wa_id"], msg.get("contact_name")
            )
            conversation = _get_or_create_conversation(
                cur, business_id, account["whatsapp_account_id"], contact["id"]
            )

            cur.execute(
                """
                INSERT INTO messages (
                    business_id, conversation_id, direction, sender_type,
                    message_type, body, wa_message_id, status, raw_payload
                )
                VALUES (%s, %s, 'inbound', 'customer', %s, %s, %s, 'received', %s)
                ON CONFLICT (wa_message_id)
                    WHERE wa_message_id IS NOT NULL
                    DO NOTHING
                RETURNING id
                """,
                (
                    business_id,
                    conversation["id"],
                    msg["message_type"],
                    msg.get("body"),
                    msg["wa_message_id"],
                    Jsonb(msg.get("raw") or {}),
                ),
            )
            inserted = cur.fetchone()

            if not inserted:
                return {"duplicate": True}

            _touch_conversation(cur, conversation["id"])

            return {
                "duplicate": False,
                "business_id": business_id,
                "whatsapp_account_id": account["whatsapp_account_id"],
                "bot_configuration_id": account["bot_configuration_id"],
                "contact_id": contact["id"],
                "contact_status": contact["status"],
                "conversation_id": conversation["id"],
                "conversation_status": conversation["status"],
                "bot_enabled": conversation["bot_enabled"],
                "message_id": inserted["id"],
            }


# ---------------------------------------------------------------
# 2. OUTGOING MESSAGE SAVE
# ---------------------------------------------------------------

def save_outbound_message(
    business_id,
    conversation_id,
    body: str,
    sender_type: str = "bot",
    wa_message_id: str | None = None,
    status: str = "sent",
    error_message: str | None = None,
) -> None:
    """Bot (ya human) ka bheja hua reply save karta hai. Fail hua to status='failed'."""
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO messages (
                    business_id, conversation_id, direction, sender_type,
                    message_type, body, wa_message_id, status, error_message
                )
                VALUES (%s, %s, 'outbound', %s, 'text', %s, %s, %s, %s)
                """,
                (
                    business_id,
                    conversation_id,
                    sender_type,
                    body,
                    wa_message_id,
                    status,
                    error_message,
                ),
            )
            _touch_conversation(cur, conversation_id)


# ---------------------------------------------------------------
# 3. DELIVERY STATUS UPDATE
# ---------------------------------------------------------------

def update_message_status(
    wa_message_id: str, status: str, error_message: str | None = None
) -> None:
    """
    Meta ka status webhook (sent/delivered/read/failed) apply karta hai.
    'read' ke baad 'delivered' aa jaye to status peeche nahi jaata.
    """
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            if status == "failed":
                cur.execute(
                    """
                    UPDATE messages
                    SET status = 'failed', error_message = %s
                    WHERE wa_message_id = %s AND direction = 'outbound'
                    """,
                    (error_message, wa_message_id),
                )
            elif status in _STATUS_ORDER:
                cur.execute(
                    """
                    UPDATE messages
                    SET status = %(new)s
                    WHERE wa_message_id = %(wamid)s
                      AND direction = 'outbound'
                      AND array_position(%(order)s::text[], status)
                          < array_position(%(order)s::text[], %(new)s)
                    """,
                    {"new": status, "wamid": wa_message_id, "order": _STATUS_ORDER},
                )


# ---------------------------------------------------------------
# 4. CHAT HISTORY (LLM context)
# ---------------------------------------------------------------

def get_chat_history(conversation_id, limit: int = 10) -> list[dict]:
    """
    Conversation ke last `limit` messages purane se naye order me deta hai:
        [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]

    NOTE: Customer ka current message pehle hi save ho chuka hota hai,
    isliye history me wo last item hoga. LLM ko dobara mat bhejna.
    """
    with get_db_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT sender_type, body
                FROM messages
                WHERE conversation_id = %s
                  AND body IS NOT NULL
                  AND btrim(body) <> ''
                  AND status <> 'failed'
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (conversation_id, limit),
            )
            rows = cur.fetchall()

    rows.reverse()  # purana pehle, naya baad me

    return [
        {
            "role": "user" if r["sender_type"] == "customer" else "assistant",
            "content": r["body"],
        }
        for r in rows
    ]