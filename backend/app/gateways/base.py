"""
Payment Gateway Base Interface

Abstract base class for payment gateway implementations.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class PaymentLinkResponse:
    """Response from creating a payment link."""
    payment_link_id: str
    payment_link_url: str
    amount: int  # in paise
    currency: str
    status: str
    expires_at: Optional[int] = None


@dataclass
class WebhookVerificationResult:
    """Result of webhook signature verification."""
    valid: bool
    payment_id: Optional[str] = None
    order_id: Optional[str] = None
    status: Optional[str] = None
    amount: Optional[int] = None
    error: Optional[str] = None


class PaymentGateway(ABC):
    """Abstract base class for payment gateways."""
    
    @abstractmethod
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
        Create a payment link for the given amount.
        
        Args:
            amount: Amount in paise (e.g., 10000 = ₹100)
            currency: Currency code (e.g., "INR")
            description: Payment description
            customer_phone: Customer's phone number
            customer_email: Customer's email (optional)
            order_id: Internal order ID for reference
            notes: Additional metadata
            
        Returns:
            PaymentLinkResponse with payment link details
        """
        pass
    
    @abstractmethod
    def verify_webhook_signature(
        self,
        payload: bytes,
        signature: str,
    ) -> WebhookVerificationResult:
        """
        Verify webhook signature from payment gateway.
        
        Args:
            payload: Raw request body
            signature: Signature header from gateway
            
        Returns:
            WebhookVerificationResult with verification status and parsed data
        """
        pass
    
    @abstractmethod
    def get_webhook_event_type(self, payload: dict) -> str:
        """
        Determine the event type from webhook payload.
        
        Args:
            payload: Parsed webhook payload
            
        Returns:
            Event type string (e.g., "payment.captured", "payment.failed")
        """
        pass


class GatewayRegistry:
    """Registry for payment gateway implementations."""
    
    _gateways: dict[str, PaymentGateway] = {}
    
    @classmethod
    def register(cls, name: str, gateway: PaymentGateway) -> None:
        """Register a gateway implementation."""
        cls._gateways[name] = gateway
    
    @classmethod
    def get(cls, name: str) -> PaymentGateway:
        """Get a gateway by name."""
        if name not in cls._gateways:
            raise ValueError(f"Gateway '{name}' not registered. Available: {list(cls._gateways.keys())}")
        return cls._gateways[name]
    
    @classmethod
    def list_gateways(cls) -> list[str]:
        """List registered gateway names."""
        return list(cls._gateways.keys())