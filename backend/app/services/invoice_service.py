"""
Invoice generation service

Creates PDF invoice automatically
after payment confirmation.
"""
from __future__ import annotations

# PDF generator
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

# date generator
from datetime import datetime

# shop configuration
from ..config import SHOP_NAME, GST_NUMBER, SHOP_ADDRESS
import os


def generate_invoice(order_id, product, qty, amount, customer, payment_ref=None):
    """
    Generate PDF invoice for an order.
    
    Args:
        order_id: Unique order identifier
        product: Product name
        qty: Quantity ordered
        amount: Total amount
        customer: Customer identifier
        payment_ref: Payment reference (optional)
    
    Returns:
        str: Path to generated invoice file
    """
    # Store invoices under the backend directory, regardless of the process CWD.
    backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    invoices_dir = os.path.join(backend_dir, "invoices")
    os.makedirs(invoices_dir, exist_ok=True)
    file_name = os.path.join(invoices_dir, f"invoice_{order_id}.pdf")

    # Create PDF
    pdf = canvas.Canvas(file_name, pagesize=letter)

    # Current invoice date
    invoice_date = datetime.now().strftime("%d-%m-%Y")

    # ===== SHOP DETAILS =====
    pdf.drawString(200, 750, str(SHOP_NAME))
    pdf.drawString(50, 730, f"Address: {SHOP_ADDRESS}")
    pdf.drawString(50, 710, f"GST: {GST_NUMBER}")

    # ===== INVOICE DETAILS =====
    pdf.drawString(50, 670, f"Invoice Number: {order_id}")
    pdf.drawString(50, 650, f"Invoice Date: {invoice_date}")

    # ===== CUSTOMER DETAILS =====
    pdf.drawString(50, 610, f"Customer: {customer}")

    # ===== PRODUCT DETAILS =====
    pdf.drawString(50, 570, f"Product: {product}")
    pdf.drawString(50, 550, f"Quantity: {qty}")

    # ===== PAYMENT DETAILS =====
    if payment_ref:
        pdf.drawString(50, 510, f"Payment Reference: {payment_ref}")

    # ===== TOTAL =====
    pdf.drawString(50, 470, f"Total Amount: ₹{amount}")

    # Footer
    pdf.drawString(50, 430, "Thank you for your purchase!")

    # Save PDF
    pdf.save()

    return file_name


# Export function
__all__ = ['generate_invoice']