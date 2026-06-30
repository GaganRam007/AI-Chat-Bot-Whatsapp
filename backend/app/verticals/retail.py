"""
Retail/catalog vertical: product browsing, ordering, tracking.
Default vertical used when none is specified.
"""
from __future__ import annotations

from twilio.twiml.messaging_response import MessagingResponse

from ..database import SessionLocal
from ..models import Product, Order
from ..services.payment_service import generate_upi_link, verify_payment_reference
from ..services.invoice_service import generate_invoice
from . import MessageHandler


class RetailHandler(MessageHandler):
    """WhatsApp message handler for retail businesses (catalog, orders, tracking)."""

    def get_business_products(self, business_id: int) -> list[dict]:
        db = SessionLocal()
        try:
            products = db.query(Product).filter(Product.business_id == business_id).all()
            return [{"id": p.id, "name": p.name, "price": p.price, "stock": p.stock} for p in products]
        finally:
            db.close()

    def create_order(self, business_id: int, product_name: str, quantity: int, amount: float, customer_phone: str) -> str:
        import time
        import hashlib
        import secrets
        db = SessionLocal()
        try:
            phone_hash = hashlib.md5(customer_phone.encode()).hexdigest()[:4].upper()
            timestamp = str(int(time.time()))[-5:]
            nonce = secrets.token_hex(2).upper()
            order_id = f"ORD-{phone_hash}-{timestamp}{nonce}"
            new_order = Order(
                business_id=business_id,
                order_id=order_id,
                product_name=product_name,
                quantity=quantity,
                amount=amount,
                customer_phone=customer_phone,
                status="Pending",
            )
            db.add(new_order)
            db.commit()
            return order_id
        finally:
            db.close()

    def get_order(self, business_id: int, order_id: str) -> Order | None:
        db = SessionLocal()
        try:
            return db.query(Order).filter(
                Order.business_id == business_id, Order.order_id == order_id
            ).first()
        finally:
            db.close()

    def update_order_status(self, business_id: int, order_id: str, status: str) -> bool:
        db = SessionLocal()
        try:
            order = db.query(Order).filter(
                Order.business_id == business_id, Order.order_id == order_id
            ).first()
            if order:
                order.status = status
                db.commit()
                return True
            return False
        finally:
            db.close()

    def handle(self, message: str, business, sender: str) -> str:
        resp = MessagingResponse()
        msg = message.lower().strip()

        if not msg:
            resp.message("Please send a message (e.g., HI).")
        elif msg in ("hi", "hello", "hey"):
            resp.message(
                f"Welcome to {business.name}\n\n"
                "1 View Catalog\n"
                "2 Order (send: order <id>)\n"
                "3 Track Order (send: track <order_id>)"
            )
        elif msg == "1":
            products = self.get_business_products(business.id)
            menu = "Menu\n\n"
            for p in products:
                menu += f"{p['id']} {p['name']} Rs{p['price']}\n"
            resp.message(menu)
        elif msg.startswith("order"):
            self._handle_order(msg, business, sender, resp)
        elif msg.startswith("paid"):
            self._handle_paid(msg, business, resp)
        elif msg.startswith("track"):
            self._handle_track(msg, business, resp)
        else:
            resp.message("Invalid command. Type HI.")

        return str(resp)

    def _handle_order(self, message: str, business, sender: str, resp: MessagingResponse) -> None:
        try:
            parts = message.split()
            product_id = int(parts[1])
            products = self.get_business_products(business.id)
            product = next((p for p in products if p["id"] == product_id), None)
            if not product:
                resp.message("Product not found. Reply with 1 to see the catalog.")
                return
            order_id = self.create_order(business.id, product["name"], 1, product["price"], sender)
            payment_link = generate_upi_link(product["price"])
            resp.message(
                f"Order ID: {order_id}\n"
                f"Product: {product['name']}\n"
                f"Amount: Rs{product['price']}\n\n"
                f"Pay here:\n{payment_link}"
            )
        except (IndexError, ValueError):
            resp.message("Invalid format. To order, send: order <id> (e.g., order 2)")

    def _handle_paid(self, message: str, business, resp: MessagingResponse) -> None:
        if business.payment_mode == "gateway":
            resp.message("Payment is processed automatically through our payment gateway. Please wait for confirmation.")
            return
        parts = message.split()
        if len(parts) < 2:
            resp.message("Invalid format. Send: paid <order_id> <reference(optional)>")
            return
        order_id = parts[1].strip()
        payment_ref = parts[2] if len(parts) > 2 else None
        if payment_ref and not verify_payment_reference(payment_ref):
            resp.message("Invalid payment reference. Please check and send again.")
            return
        order = self.get_order(business.id, order_id)
        if not order:
            resp.message(f"Order {order_id} not found. Please check your Order ID.")
            return
        self.update_order_status(business.id, order_id, "Paid")
        invoice_path = generate_invoice(order_id, order.product_name, order.quantity, order.amount, order.customer_phone, payment_ref)
        resp.message(
            f"Payment confirmed\n"
            f"Invoice generated.\n"
            f"Order ID: {order_id}\n"
            f"Your order is being prepared."
        )

    def _handle_track(self, message: str, business, resp: MessagingResponse) -> None:
        parts = message.split(maxsplit=1)
        if len(parts) < 2:
            resp.message("Send: track <order_id> (e.g., track ORD-ABCD-12345)")
            return
        order_id = parts[1].strip()
        order = self.get_order(business.id, order_id)
        if not order:
            resp.message(f"Order {order_id} not found.")
            return
        resp.message(
            f"Order ID: {order.order_id}\n"
            f"Status: {order.status}\n"
            f"Product: {order.product_name}\n"
            f"Amount: Rs{order.amount}"
        )
