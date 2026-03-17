"""
Webhook for WhatsApp messages

Handles customer interaction.
"""
from __future__ import annotations

from fastapi import APIRouter, Request, Response
from twilio.request_validator import RequestValidator

# Twilio messaging response generator
from twilio.twiml.messaging_response import MessagingResponse

# Import product and order fetching service
from ..services.sheets_service import get_products, get_orders

# Import payment service
from ..services.payment_service import generate_upi_link

# Import order services
from ..services.order_service import create_order, get_order_by_order_id, update_order_status

# Import logger
from ..utils.logger import logger
from ..services.invoice_service import generate_invoice
from ..services.payment_service import verify_payment_reference
from ..config import TWILIO_AUTH_TOKEN, TWILIO_VALIDATE_SIGNATURE

router = APIRouter()
@router.post("/webhook")

# Main message handler
async def whatsapp_webhook(request: Request) -> Response:
    """
    Handle Twilio WhatsApp webhook requests.

    The endpoint expects Twilio-style form fields such as:
    - Body: message content
    - From: sender identifier (e.g. "whatsapp:+91...")

    Returns TwiML XML (`application/xml`).
    """

    # Optional: validate that the request really came from Twilio.
    if TWILIO_VALIDATE_SIGNATURE and TWILIO_AUTH_TOKEN:
        try:
            signature = request.headers.get("X-Twilio-Signature", "")
            form = await request.form()
            validator = RequestValidator(TWILIO_AUTH_TOKEN)
            if not validator.validate(str(request.url), dict(form), signature):
                logger.warning("Rejected webhook: invalid Twilio signature")
                resp = MessagingResponse()
                resp.message("Unauthorized request.")
                return Response(content=str(resp), media_type="application/xml", status_code=403)
        except Exception:
            logger.exception("Twilio signature validation failed unexpectedly")
            resp = MessagingResponse()
            resp.message("Request validation error.")
            return Response(content=str(resp), media_type="application/xml", status_code=400)

    # Extract incoming form data
    data = await request.form()

    # Message text from customer
    message = (data.get("Body") or "").strip()

    # Customer phone number
    sender = (data.get("From") or "").strip()

    # Create WhatsApp response object
    resp = MessagingResponse()

    # Convert message to lowercase for easier logic
    message_lower = message.lower().strip()

    if not message_lower:
        resp.message("Please send a message (e.g., HI).")
        return Response(content=str(resp), media_type="application/xml")

    # Greeting logic
    if message_lower in {"hi", "hello", "hey"}:

        resp.message(
            "Welcome to Style Threads Clothing\n\n"
            "1 View Catalog\n"
            "2 Order (send: order <id>)\n"
            "3 Track Order (send: track <order_id>)"
        )


    # View menu logic
    elif message_lower == "1":

        # Fetch products from sheet
        products = get_products()

        menu = "Menu\n\n"

        for p in products:
            menu += f"{p['id']} {p['name']} ₹{p['price']}\n"

        resp.message(menu)


    # Order logic
    elif message_lower.startswith("order"):

        try:
            parts = message.split()
            product_id = int(parts[1])
            products = get_products()
            
            product = next((p for p in products if p["id"] == product_id), None)
            
            if not product:
                resp.message("Product not found. Reply with 1 to see the catalog.")
                return Response(content=str(resp), media_type="application/xml")

            amount = product["price"]

            order_id = create_order(product["name"], 1, amount, sender)

            payment_link = generate_upi_link(amount)

            resp.message(
                f"Order ID: {order_id}\n"
                f"Product: {product['name']}\n"
                f"Amount: ₹{amount}\n\n"
                f"Pay here:\n{payment_link}"
            )
        except (IndexError, ValueError):
            resp.message("Invalid format. To order, send: order <id> (e.g., order 2)")

    elif message_lower.startswith("paid"):

        parts = message.split()

        if len(parts) < 2:
            resp.message("Invalid format. Send: paid <order_id> <reference(optional)>")
            return Response(content=str(resp), media_type="application/xml")

        order_id = parts[1].strip()

        payment_ref = parts[2] if len(parts) > 2 else None

        # verify payment reference if provided
        if payment_ref and not verify_payment_reference(payment_ref):
            resp.message("Invalid payment reference. Please check and send again.")
            return Response(content=str(resp), media_type="application/xml")

        # Fetch order data from DB
        order = get_order_by_order_id(order_id)
        
        if not order:
            resp.message(f"Order {order_id} not found. Please check your Order ID.")
            return Response(content=str(resp), media_type="application/xml")

        # In real system we would verify payment
        update_order_status(order_id, "Paid")

        # Generate invoice
        invoice_path = generate_invoice(
            order_id,
            order.product_name,
            order.quantity,
            order.amount,
            order.customer_phone,
            payment_ref
        )

        resp.message(
            f"Payment confirmed ✅\n"
            f"Invoice generated.\n"
            f"Order ID: {order_id}\n"
            f"Your order is being prepared."
        )
    elif message_lower.startswith("track"):
        parts = message.split(maxsplit=1)
        if len(parts) < 2:
            resp.message("Send: track <order_id> (e.g., track ORD-ABCD-12345)")
            return Response(content=str(resp), media_type="application/xml")

        order_id = parts[1].strip()
        order = get_order_by_order_id(order_id)
        if not order:
            resp.message(f"Order {order_id} not found.")
            return Response(content=str(resp), media_type="application/xml")

        resp.message(
            f"Order ID: {order.order_id}\n"
            f"Status: {order.status}\n"
            f"Product: {order.product_name}\n"
            f"Amount: ₹{order.amount}"
        )
    else:

        resp.message("Invalid command. Type HI.")

    return Response(content=str(resp), media_type="application/xml")
