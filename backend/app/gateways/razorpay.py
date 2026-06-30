"""
Razorpay Payment Gateway Implementation

Handles Razorpay payment links and webhook verification.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
from typing import Optional

import razorpay

from .base import PaymentGateway, PaymentLinkResponse, WebhookVerificationResult

logger = logging.getLogger(__name__)


class RazorpayGateway(PaymentGateway):
    """Razorpay payment gateway implementation."""
    
    def __init__(self, key_id: str, key_secret: str, webhook_secret: str):
        """
        Initialize Razorpay gateway.
        
        Args:
            key_id: Razorpay Key ID
            key_secret: Razorpay Key Secret
            webhook_secret: Webhook secret for signature verification
        """
        self.client = razorpay.Client(auth=(key_id, key_secret))
        self.webhook_secret = webhook_secret
    
    def create_payment_link(
        self,
        amount: int,  # amount in paise
        currency: str,
        description: str,
        customer_phone: str,
        customer_email: Optional[str] = None,
        order_id: Optional[str] = None,
        notes: Optional[dict] = None,
    ) -> PaymentLinkResponse:
        """
        Create a Razorpay payment link.
        
        Args:
            amount: Amount in paise
            currency: Currency code (e.g., "INR")
            description: Payment description
            customer_phone: Customer's phone number
            customer_email: Customer's email (optional)
            order_id: Internal order ID for reference
            notes: Additional metadata
            
        Returns:
            PaymentLinkResponse with payment link details
        """
        try:
            # Prepare payment link data
            payment_link_data = {
                "amount": amount,
                "currency": currency,
                "description": description,
                "customer": {
                    "contact": customer_phone,
                },
                "notify": {
                    "sms": True,
                    "whatsapp": True,
                },
                "reminder_enable": True,
                "notes": notes or {},
            }
            
            if customer_email:
                payment_link_data["customer"]["email"] = customer_email
            
            if order_id:
                payment_link_data["notes"]["order_id"] = order_id
            
            # Create payment link
            response = self.client.payment_link.create(payment_link_data)
            
            return PaymentLinkResponse(
                payment_link_id=response["id"],
                payment_link_url=response["short_url"],
                amount=response["amount"],
                currency=response["currency"],
                status=response["status"],
                expires_at=response.get("expire_at"),
            )
        except Exception as e:
            logger.exception("Failed to create Razorpay payment link")
            raise ValueError(f"Failed to create payment link: {str(e)}")
    
    def verify_webhook_signature(
        self,
        payload: bytes,
        signature: str,
    ) -> WebhookVerificationResult:
        """
        Verify Razorpay webhook signature.
        
        Args:
            payload: Raw request body
            signature: X-Razorpay-Signature header
            
        Returns:
            WebhookVerificationResult with verification status
        """
        try:
            # Verify signature using HMAC SHA256
            expected_signature = hmac.new(
                self.webhook_secret.encode(),
                payload,
                hashlib.sha256
            ).hexdigest()
            
            if not hmac.compare_digest(expected_signature, signature):
                logger.warning("Invalid Razorpay webhook signature")
                return WebhookVerificationResult(
                    valid=False,
                    error="Invalid signature"
                )
            
            # Parse payload
            payload_dict = json.loads(payload.decode())
            
            # Extract payment details
            payment_entity = payload_dict.get("payload", {}).get("payment", {}).get("entity", {})
            
            return WebhookVerificationResult(
                valid=True,
                payment_id=payment_entity.get("id"),
                order_id=payment_entity.get("order_id"),
                status=payment_entity.get("status"),
                amount=payment_entity.get("amount"),
            )
        except Exception as e:
            logger.exception("Failed to verify Razorpay webhook signature")
            return WebhookVerificationResult(
                valid=False,
                error=f"Verification failed: {str(e)}"
            )
    
    def get_webhook_event_type(self, payload: dict) -> str:
        """
        Determine event type from Razorpay webhook payload.
        
        Args:
            payload: Parsed webhook payload
            
        Returns:
            Event type string
        """
        event = payload.get("event", "")
        
        # Map Razorpay events to standard types
        if event == "payment.captured":
            return "payment.captured"
        elif event == "payment.failed":
            return "payment.failed"
        elif event == "payment.authorized":
            return "payment.authorized"
        elif event == "order.paid":
            return "order.paid"
        elif event == "refund.created":
            return "refund.created"
        else:
            return event


def create_razorpay_gateway(key_id: str, key_secret: str, webhook_secret: str) -> RazorpayGateway:
    """Factory function to create Razorpay gateway instance."""
    return RazorpayGateway(key_id, key_secret, webhook_secret)