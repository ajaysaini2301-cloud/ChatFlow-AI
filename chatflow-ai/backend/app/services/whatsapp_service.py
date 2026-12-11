# backend/app/services/whatsapp_service.py

import logging

from app.services import appointment_service, conversation_service
from app.utils import whatsapp_helpers
from app.utils.whatsapp_helpers import WhatsAppSendError

logger = logging.getLogger(__name__)

FALLBACK_REPLY = (
    "Sorry, abhi kuch technical dikkat aa rahi hai. "
    "Thodi der baad dobara try karein."
)
UNSUPPORTED_REPLY = "Abhi main sirf text messages samajh sakta hoon. Kripya apna jawab likhkar bhejein."


# ---------------------------------------------------------------
# 1. ENTRY POINT (route yahi call karta hai)
# ---------------------------------------------------------------

def process_webhook(payload: dict) -> None:
    messages, statuses = whatsapp_helpers.parse_webhook(payload)

    for st in statuses:
        try:
            conversation_service.update_message_status(
                st["wa_message_id"], st["status"], st["error_message"]
            )
        except Exception:
            logger.exception("Status update failed for %s", st["wa_message_id"])

    for msg in messages:
        # Ek message fail ho to baaki messages process hote rahein
        try:
            _handle_message(msg)
        except Exception:
            logger.exception("Failed to handle message %s", msg.get("wa_message_id"))


# ---------------------------------------------------------------
# 2. EK MESSAGE KA POORA FLOW
# ---------------------------------------------------------------

def _handle_message(msg: dict) -> None:
    ctx = conversation_service.register_inbound_message(msg)

    if ctx is None:       # is number ka account hamare paas nahi hai
        return
    if ctx["duplicate"]:  # Meta ne retry kiya, pehle hi process ho chuka hai
        return
    if ctx["contact_status"] == "blocked":
        return
    if not ctx["bot_enabled"] or ctx["conversation_status"] == "handoff":
        return            # human agent chat sambhal raha hai

    whatsapp_helpers.mark_as_read(msg["phone_number_id"], msg["wa_message_id"])

    text = (msg.get("body") or "").strip()
    if not text:
        reply = UNSUPPORTED_REPLY
    else:
        reply = _generate_reply(ctx, text)

    _send_and_save(msg, ctx, reply)


def _send_and_save(msg: dict, ctx: dict, reply: str) -> None:
    try:
        wamid = whatsapp_helpers.send_text_message(
            msg["phone_number_id"], msg["wa_id"], reply
        )
        conversation_service.save_outbound_message(
            ctx["business_id"], ctx["conversation_id"], reply,
            wa_message_id=wamid, status="sent",
        )
    except WhatsAppSendError as exc:
        conversation_service.save_outbound_message(
            ctx["business_id"], ctx["conversation_id"], reply,
            status="failed", error_message=str(exc)[:500],
        )


# ---------------------------------------------------------------
# 3. REPLY (rule-based, LLM nahi)
# ---------------------------------------------------------------

def _generate_reply(ctx: dict, text: str) -> str:
    """
    Reply banane ka saara logic appointment_service me hai.
    Wo customer ka current step dekhkar agla sawal / jawab return karta hai.
    """
    try:
        return appointment_service.handle_message(ctx, text)
    except Exception:
        logger.exception("Rule-based reply failed")
        return FALLBACK_REPLY