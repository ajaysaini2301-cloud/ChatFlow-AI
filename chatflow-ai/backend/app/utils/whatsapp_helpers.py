# backend/app/utils/whatsapp_helpers.py

import logging
import os

import requests

logger = logging.getLogger(__name__)

GRAPH_API_VERSION = os.getenv("WHATSAPP_API_VERSION", "v21.0")
GRAPH_API_BASE = f"https://graph.facebook.com/{GRAPH_API_VERSION}"
REQUEST_TIMEOUT = 10  # seconds


class WhatsAppSendError(Exception):
    """WhatsApp par message bhejne me error aaye to ye raise hota hai."""


# ---------------------------------------------------------------
# 1. INCOMING PAYLOAD PARSE
# ---------------------------------------------------------------

# Meta ke message types ko hamare messages.message_type se map karte hain
_TYPE_MAP = {
    "text": "text",
    "interactive": "text",   # button / list reply ka title text ban jaata hai
    "button": "text",
    "image": "image",
    "audio": "audio",
    "video": "video",
    "document": "document",
    "location": "location",
}


def _extract_body(msg: dict) -> str | None:
    """Message se text nikalta hai (agar ho)."""
    msg_type = msg.get("type")

    if msg_type == "text":
        return msg.get("text", {}).get("body")

    if msg_type == "interactive":
        interactive = msg.get("interactive", {})
        reply = interactive.get("button_reply") or interactive.get("list_reply") or {}
        return reply.get("title")

    if msg_type == "button":
        return msg.get("button", {}).get("text")

    # image/document me caption ho sakta hai
    if msg_type in ("image", "video", "document"):
        return msg.get(msg_type, {}).get("caption")

    return None


def parse_webhook(payload: dict) -> tuple[list[dict], list[dict]]:
    """
    Meta ke webhook payload se (messages, statuses) nikalta hai.

    messages = customer ke incoming messages
    statuses = hamare bheje gaye messages ka delivery status (sent/delivered/read)
    """
    messages: list[dict] = []
    statuses: list[dict] = []

    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            if change.get("field") != "messages":
                continue

            value = change.get("value", {})
            phone_number_id = value.get("metadata", {}).get("phone_number_id")

            # wa_id -> customer ka profile name
            names = {
                c.get("wa_id"): c.get("profile", {}).get("name")
                for c in value.get("contacts", [])
            }

            for msg in value.get("messages", []):
                wa_id = msg.get("from")
                raw_type = msg.get("type", "other")

                messages.append({
                    "phone_number_id": phone_number_id,
                    "wa_id": wa_id,
                    "contact_name": names.get(wa_id),
                    "wa_message_id": msg.get("id"),
                    "message_type": _TYPE_MAP.get(raw_type, "other"),
                    "body": _extract_body(msg),
                    "raw": msg,
                })

            for st in value.get("statuses", []):
                error = (st.get("errors") or [{}])[0]
                statuses.append({
                    "phone_number_id": phone_number_id,
                    "wa_message_id": st.get("id"),
                    "status": st.get("status"),  # sent / delivered / read / failed
                    "error_message": error.get("title") or error.get("message"),
                })

    return messages, statuses


# ---------------------------------------------------------------
# 2. SEND MESSAGES
# ---------------------------------------------------------------

def _headers(access_token: str | None) -> dict:
    token = access_token or os.getenv("WHATSAPP_ACCESS_TOKEN")
    if not token:
        raise WhatsAppSendError("WhatsApp access token missing")
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }


def send_text_message(
    phone_number_id: str,
    to: str,
    body: str,
    access_token: str | None = None,
) -> str:
    """
    Customer ko text reply bhejta hai.
    Success par WhatsApp ka message id (wamid...) return karta hai.
    """
    url = f"{GRAPH_API_BASE}/{phone_number_id}/messages"
    data = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "text",
        "text": {"preview_url": False, "body": body[:4096]},  # WhatsApp limit 4096
    }

    try:
        resp = requests.post(
            url, json=data, headers=_headers(access_token), timeout=REQUEST_TIMEOUT
        )
    except requests.RequestException as exc:
        logger.exception("WhatsApp send request failed")
        raise WhatsAppSendError(str(exc)) from exc

    if resp.status_code >= 400:
        logger.error("WhatsApp send failed: %s %s", resp.status_code, resp.text)
        raise WhatsAppSendError(f"{resp.status_code}: {resp.text}")

    return resp.json()["messages"][0]["id"]


def mark_as_read(
    phone_number_id: str,
    wa_message_id: str,
    access_token: str | None = None,
) -> None:
    """
    Customer ke message par blue tick lagata hai.
    Ye optional hai, fail ho jaye to chatbot ka flow nahi rukna chahiye.
    """
    url = f"{GRAPH_API_BASE}/{phone_number_id}/messages"
    data = {
        "messaging_product": "whatsapp",
        "status": "read",
        "message_id": wa_message_id,
    }

    try:
        requests.post(
            url, json=data, headers=_headers(access_token), timeout=REQUEST_TIMEOUT
        )
    except (requests.RequestException, WhatsAppSendError):
        logger.warning("mark_as_read failed for %s", wa_message_id)