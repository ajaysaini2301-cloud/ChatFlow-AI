# backend/app/routes/whatsapp_routes.py

import hashlib
import hmac
import logging
import os

from flask import Blueprint, request

from app.services import whatsapp_service

logger = logging.getLogger(__name__)

whatsapp_bp = Blueprint("whatsapp", __name__, url_prefix="/webhook")


def _is_valid_signature(raw_body: bytes, signature_header: str | None) -> bool:
    app_secret = os.getenv("WHATSAPP_APP_SECRET")

    if not app_secret:
        logger.warning("WHATSAPP_APP_SECRET not set, signature check skipped")
        return True

    if not signature_header or not signature_header.startswith("sha256="):
        return False

    expected = hmac.new(
        app_secret.encode("utf-8"), raw_body, hashlib.sha256
    ).hexdigest()
    received = signature_header.split("=", 1)[1]
    return hmac.compare_digest(expected, received)


@whatsapp_bp.get("/whatsapp")
def verify_webhook():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if mode == "subscribe" and token == os.getenv("WHATSAPP_VERIFY_TOKEN"):
        logger.info("WhatsApp webhook verified")
        return challenge, 200

    logger.warning("WhatsApp webhook verification failed")
    return "Forbidden", 403


@whatsapp_bp.post("/whatsapp")
def receive_webhook():
    raw_body = request.get_data()

    if not _is_valid_signature(raw_body, request.headers.get("X-Hub-Signature-256")):
        logger.warning("Invalid webhook signature")
        return "Invalid signature", 403

    payload = request.get_json(silent=True)
    if not payload:
        return "Bad request", 400

    try:
        whatsapp_service.process_webhook(payload)
    except Exception:
        logger.exception("Error while processing WhatsApp webhook")

    return "OK", 200