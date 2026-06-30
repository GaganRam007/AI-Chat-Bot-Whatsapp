"""
Cashfree Payment Gateway Implementation (stub).

Handles Cashfree payment links and webhook verification.
To complete integration, add your Cashfree API credentials and implement
the methods below using the Cashfree PG SDK.
"""
from __future__ import annotations

import logging
from typing import Optional

from .base import PaymentGateway, PaymentLinkResponse, WebhookVerificationResult

logger = logging.getLogger(__name__)


class CashfreeGateway(PaymentGateway):
    """Cashfree payment gateway implementation (stub)."""

    def __init__(self, api_id: str, api_secret: str, webhook_secret: str):
        self.api_id = api_id
        self.api_secret = api_secret
        self.webhook_secret = webhook_secret

    def create_payment_link(
        self,
        amount: int,
        currency: str,
        description: str,
        customer_phone: str,
        customer_email: Optional[str] = None,
        order_id: Optional[str] = None,
        notes: Optional[dict] = None,
    ) -> PaymentLinkResponse:
        """
        Create a Cashfree payment link.
        Implement using Cashfree's create order API.
        """
        raise NotImplementedError("Cashfree gateway not yet implemented")

    def verify_webhook_signature(
        self,
        payload: bytes,
        signature: str,
    ) -> WebhookVerificationResult:
        """
        Verify Cashfree webhook signature.
        Cashfree uses HMAC-SHA256 with the webhook secret.
        """
        raise NotImplementedError("Cashfree gateway not yet implemented")

    def get_webhook_event_type(self, payload: dict) -> str:
        """Map Cashfree webhook event types to standard types."""
        event = payload.get("type", "")
        mapping = {
            "PAYMENT_SUCCESS_WEBHOOK": "payment.captured",
            "PAYMENT_FAILED_WEBHOOK": "payment.failed",
        }
        return mapping.get(event, event)


def create_cashfree_gateway(api_id: str, api_secret: str, webhook_secret: str) -> CashfreeGateway:
    """Factory function to create Cashfree gateway instance."""
    return CashfreeGateway(api_id, api_secret, webhook_secret)
