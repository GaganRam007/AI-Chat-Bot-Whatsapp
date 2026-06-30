"""
Payment Gateway Registry

Registers and manages payment gateway implementations.
"""
from __future__ import annotations

from .base import GatewayRegistry
from .razorpay import RazorpayGateway, create_razorpay_gateway
from ..config import RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET, RAZORPAY_WEBHOOK_SECRET


def initialize_gateways() -> None:
    """Initialize and register all payment gateways."""
    # Register Razorpay if credentials are available
    if RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET and RAZORPAY_WEBHOOK_SECRET:
        try:
            razorpay_gateway = create_razorpay_gateway(
                RAZORPAY_KEY_ID,
                RAZORPAY_KEY_SECRET,
                RAZORPAY_WEBHOOK_SECRET
            )
            GatewayRegistry.register("razorpay", razorpay_gateway)
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"Failed to initialize Razorpay gateway: {e}")
    else:
        import logging
        logging.getLogger(__name__).info("Razorpay credentials not configured, skipping gateway registration")


def get_gateway(gateway_name: str):
    """Get a gateway instance by name."""
    return GatewayRegistry.get(gateway_name)


def get_available_gateways() -> list[str]:
    """Get list of available gateway names."""
    return GatewayRegistry.list_gateways()


# Initialize on import
initialize_gateways()