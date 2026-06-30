"""
Razorpay Webhook Handler

Handles Razorpay payment webhook events.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Request, Response, Depends, HTTPException, status, Header

from ..gateways.registry import get_gateway
from ..gateways.base import WebhookVerificationResult
from ..database import SessionLocal
from ..models import Order, PaymentEvent
from ..utils.logger import logger

router = APIRouter()


@router.post("/payment/webhook/razorpay")
async def razorpay_webhook(
    request: Request,
    x_razorpay_signature: Optional[str] = Header(None),
) -> Response:
    """
    Handle Razorpay payment webhook.
    
    Expected headers:
    - X-Razorpay-Signature: Webhook signature for verification
    
    Expected payload: Razorpay webhook JSON payload
    """
    if not x_razorpay_signature:
        logger.warning("Razorpay webhook: missing X-Razorpay-Signature header")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing signature header")
    
    # Get raw payload
    payload = await request.body()
    
    try:
        # Get gateway instance
        gateway = get_gateway("razorpay")
    except ValueError as e:
        logger.error(f"Razorpay gateway not configured: {e}")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Payment gateway not configured")
    
    # Verify signature
    verification: WebhookVerificationResult = gateway.verify_webhook_signature(payload, x_razorpay_signature)
    
    if not verification.valid:
        logger.warning(f"Razorpay webhook: invalid signature - {verification.error}")
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid webhook signature")
    
    # Parse payload for event type
    try:
        payload_dict = json.loads(payload.decode())
    except Exception as e:
        logger.exception("Razorpay webhook: failed to parse payload")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid payload")
    
    event_type = gateway.get_webhook_event_type(payload_dict)
    payment_id = verification.payment_id
    order_id = verification.order_id
    payment_status = verification.status
    amount = verification.amount
    
    logger.info(f"Razorpay webhook: {event_type} - payment_id={payment_id}, order_id={order_id}, status={payment_status}")
    
    # Process based on event type
    if event_type in ("payment.captured", "payment.authorized", "order.paid"):
        # Payment successful - update order status
        await handle_payment_success(
            payment_id=payment_id,
            order_id=order_id,
            status=payment_status,
            amount=amount,
            webhook_payload=payload.decode(),
        )
    elif event_type == "payment.failed":
        # Payment failed
        await handle_payment_failed(
            payment_id=payment_id,
            order_id=order_id,
            amount=amount,
            webhook_payload=payload.decode(),
        )
    
    return Response(content="OK", status_code=200)


async def handle_payment_success(
    payment_id: str,
    order_id: str,
    status: str,
    amount: int,
    webhook_payload: str,
) -> None:
    """Handle successful payment - update order and record event."""
    db = SessionLocal()
    try:
        # Find order by gateway order ID (which is the Razorpay order_id)
        order = db.query(Order).filter(Order.gateway_order_id == order_id).first()
        
        if not order:
            logger.warning(f"Order not found for Razorpay order_id: {order_id}")
            return
        
        # Update order status
        order.status = "Paid"
        order.payment_reference = payment_id
        
        # Record payment event
        event = PaymentEvent(
            order_id=order.order_id,
            business_id=order.business_id,
            status="Paid",
            webhook_payload=webhook_payload,
            confirmed_at=datetime.now(timezone.utc),
        )
        db.add(event)
        db.commit()
        
        logger.info(f"Order {order.order_id} marked as Paid via Razorpay webhook")
        
        # TODO: Send WhatsApp confirmation to customer
        # This would require Twilio client with business credentials
        
    except Exception as e:
        logger.exception(f"Failed to process payment success for order {order_id}")
        db.rollback()
    finally:
        db.close()


async def handle_payment_failed(
    payment_id: str,
    order_id: str,
    amount: int,
    webhook_payload: str,
) -> None:
    """Handle failed payment - record event."""
    db = SessionLocal()
    try:
        # Find order by gateway order ID
        order = db.query(Order).filter(Order.gateway_order_id == order_id).first()
        
        if not order:
            logger.warning(f"Order not found for failed payment: {order_id}")
            return
        
        # Record payment event
        event = PaymentEvent(
            order_id=order.order_id,
            business_id=order.business_id,
            status="Failed",
            webhook_payload=webhook_payload,
            confirmed_at=datetime.now(timezone.utc),
        )
        db.add(event)
        db.commit()
        
        logger.info(f"Payment failed recorded for order {order.order_id}")
        
    except Exception as e:
        logger.exception(f"Failed to process payment failure for order {order_id}")
        db.rollback()
    finally:
        db.close()