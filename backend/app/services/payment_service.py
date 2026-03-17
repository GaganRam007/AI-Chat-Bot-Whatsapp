"""
Payment utilities.

This project uses a simple UPI deep-link generation flow. In a real deployment,
you'd integrate a payment provider/webhook to confirm payment status.
"""

from __future__ import annotations

from ..config import SHOP_NAME, UPI_ID


def generate_upi_link(amount: float) -> str:
    """
    Generate a UPI payment deep link for the configured merchant.

    This can be opened in:
    Google Pay
    PhonePe
    Paytm
    """
    return f"upi://pay?pa={UPI_ID}&pn={SHOP_NAME}&am={amount}&cu=INR"

def verify_payment_reference(reference: str) -> bool:
    """
    Perform a lightweight payment reference sanity check.

    Note: This is not a payment verification mechanism; it only validates the
    format to reduce obvious input errors.
    """
    if reference.isdigit() and len(reference) >= 6:
        return True

    return False