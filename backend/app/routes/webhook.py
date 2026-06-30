"""
Webhook for WhatsApp messages

Handles customer interaction. Twilio signature validation is MANDATORY.
Multi-tenant: resolves business by WhatsApp number (To field).
Dispatches to vertical-specific message handlers.
"""
from __future__ import annotations

from fastapi import APIRouter, Request, Response, Depends, HTTPException, status
from twilio.request_validator import RequestValidator

# Import logger
from ..utils.logger import logger
from ..config import TWILIO_AUTH_TOKEN, APP_ENV
from ..utils.limiter import limiter
from ..database import SessionLocal
from ..models import Business
from ..verticals import get_handler

router = APIRouter()


def get_business_by_whatsapp_number(whatsapp_number: str) -> Business | None:
    """Resolve business by WhatsApp number."""
    db = SessionLocal()
    try:
        return db.query(Business).filter(Business.whatsapp_number == whatsapp_number).first()
    finally:
        db.close()


async def validate_twilio_signature(request: Request) -> None:
    """
    Validate Twilio webhook signature. MANDATORY in production.
    In test/development mode, skip validation to allow local testing.
    """
    if APP_ENV in ("test", "development"):
        return
    signature = request.headers.get("X-Twilio-Signature", "")
    if not signature:
        logger.warning("Rejected webhook: missing X-Twilio-Signature header")
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Missing Twilio signature")
    
    if not TWILIO_AUTH_TOKEN:
        logger.error("TWILIO_AUTH_TOKEN not configured - cannot validate signature")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Twilio auth not configured")
    
    form = await request.form()
    validator = RequestValidator(TWILIO_AUTH_TOKEN)
    if not validator.validate(str(request.url), dict(form), signature):
        logger.warning("Rejected webhook: invalid Twilio signature")
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid Twilio signature")


async def resolve_business(request: Request) -> Business:
    """
    Resolve business from Twilio webhook 'To' field (business's WhatsApp number).
    """
    form = await request.form()
    to_number = (form.get("To") or "").strip()
    
    if not to_number:
        logger.warning("Rejected webhook: missing 'To' field")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing 'To' field")
    
    business = get_business_by_whatsapp_number(to_number)
    if not business:
        logger.warning(f"Rejected webhook: no business found for WhatsApp number {to_number}")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business not found for this WhatsApp number")
    
    return business


@router.post("/webhook")
@limiter.limit("30/minute")
async def whatsapp_webhook(request: Request, _: None = Depends(validate_twilio_signature), business: Business = Depends(resolve_business)) -> Response:
    """
    Handle Twilio WhatsApp webhook requests.

    The endpoint expects Twilio-style form fields such as:
    - Body: message content
    - From: sender identifier (e.g. "whatsapp:+91...")
    - To: business WhatsApp number (used to resolve tenant)

    Dispatches to the business's vertical handler (retail, appointments, etc.).

    Returns TwiML XML (`application/xml`).
    """
    data = await request.form()
    message = (data.get("Body") or "").strip()
    sender = (data.get("From") or "").strip()

    vertical = business.vertical or "retail"
    handler = get_handler(vertical)

    if handler:
        twiml = handler.handle(message, business, sender)
    else:
        from twilio.twiml.messaging_response import MessagingResponse
        resp = MessagingResponse()
        resp.message(f"Business type '{vertical}' is not configured. Please contact support.")
        twiml = str(resp)

    return Response(content=twiml, media_type="application/xml")