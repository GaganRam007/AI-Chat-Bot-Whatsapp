"""
Appointment-booking vertical: for salons, clinics, tutors, etc.
Manages booking, rescheduling, and cancellation of appointments.
"""
from __future__ import annotations

from datetime import datetime, timezone

from twilio.twiml.messaging_response import MessagingResponse

from ..database import SessionLocal
from ..models import Order
from . import MessageHandler


class AppointmentHandler(MessageHandler):
    """WhatsApp message handler for appointment-based businesses."""

    def get_appointments(self, business_id: int, customer_phone: str | None = None) -> list[Order]:
        db = SessionLocal()
        try:
            q = db.query(Order).filter(Order.business_id == business_id)
            if customer_phone:
                q = q.filter(Order.customer_phone == customer_phone)
            return q.order_by(Order.created_at.desc()).all()
        finally:
            db.close()

    def create_appointment(self, business_id: int, customer_phone: str, service: str, scheduled_at: str) -> str:
        import time
        import hashlib
        import secrets
        db = SessionLocal()
        try:
            phone_hash = hashlib.md5(customer_phone.encode()).hexdigest()[:4].upper()
            timestamp = str(int(time.time()))[-5:]
            nonce = secrets.token_hex(2).upper()
            order_id = f"APT-{phone_hash}-{timestamp}{nonce}"
            apt = Order(
                business_id=business_id,
                order_id=order_id,
                product_name=service,
                quantity=1,
                amount=0,
                customer_phone=customer_phone,
                status="Confirmed",
            )
            db.add(apt)
            db.commit()
            return order_id
        finally:
            db.close()

    def cancel_appointment(self, business_id: int, order_id: str, customer_phone: str) -> bool:
        db = SessionLocal()
        try:
            apt = db.query(Order).filter(
                Order.business_id == business_id,
                Order.order_id == order_id,
                Order.customer_phone == customer_phone,
            ).first()
            if apt:
                apt.status = "Cancelled"
                db.commit()
                return True
            return False
        finally:
            db.close()

    def handle(self, message: str, business, sender: str) -> str:
        resp = MessagingResponse()
        msg = message.lower().strip()

        if not msg:
            resp.message("Please send a message. Type HI to get started.")
        elif msg in ("hi", "hello", "hey", "menu"):
            resp.message(
                f"Welcome to {business.name}\n\n"
                "1 Book Appointment\n"
                "2 My Appointments\n"
                "3 Cancel Appointment (send: cancel <id>)\n"
                "4 Reschedule (send: reschedule <id>)"
            )
        elif msg == "1":
            resp.message(
                "To book an appointment, send:\n"
                "book <service> on <date> at <time>\n\n"
                "Example: book Haircut on 2026-07-01 at 14:30\n\n"
                "Available services: Haircut, Styling, Color, Facial, Manicure"
            )
        elif msg.startswith("book"):
            self._handle_book(msg, business, sender, resp)
        elif msg == "2":
            self._handle_my_appointments(business, sender, resp)
        elif msg.startswith("cancel"):
            self._handle_cancel(msg, business, sender, resp)
        elif msg.startswith("reschedule"):
            resp.message("Rescheduling is not yet available. Please cancel and rebook.")
        else:
            resp.message("Invalid command. Type HI to see options.")

        return str(resp)

    def _handle_book(self, message: str, business, sender: str, resp: MessagingResponse) -> None:
        try:
            parts = message.split(maxsplit=4)
            if len(parts) < 5:
                resp.message("Format: book <service> on <date> at <time>")
                return
            service = parts[1]
            date_str = parts[3]
            time_str = parts[4]
            scheduled = f"{date_str} {time_str}"
            order_id = self.create_appointment(business.id, sender, service.title(), scheduled)
            resp.message(
                f"Appointment confirmed!\n"
                f"ID: {order_id}\n"
                f"Service: {service.title()}\n"
                f"Scheduled: {scheduled}\n\n"
                f"Send 2 to view all your appointments."
            )
        except Exception:
            resp.message("Something went wrong. Format: book <service> on <date> at <time>")

    def _handle_my_appointments(self, business, sender: str, resp: MessagingResponse) -> None:
        appointments = self.get_appointments(business.id, sender)
        if not appointments:
            resp.message("You have no appointments.")
            return
        lines = ["Your Appointments:\n"]
        for a in appointments:
            lines.append(f"{a.order_id}: {a.product_name} - {a.status}")
        resp.message("\n".join(lines))

    def _handle_cancel(self, message: str, business, sender: str, resp: MessagingResponse) -> None:
        parts = message.split()
        if len(parts) < 2:
            resp.message("Send: cancel <appointment_id>")
            return
        order_id = parts[1].strip()
        if self.cancel_appointment(business.id, order_id, sender):
            resp.message(f"Appointment {order_id} has been cancelled.")
        else:
            resp.message(f"Appointment {order_id} not found.")
