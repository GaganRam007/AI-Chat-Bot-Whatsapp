"""
Tests: Razorpay webhook signature verification, event handling, order status updates.
"""
import os

# Must set env before importing app
os.environ["APP_ENV"] = "test"
os.environ["RAZORPAY_KEY_ID"] = "rzp_test_key"
os.environ["RAZORPAY_KEY_SECRET"] = "test_secret"
os.environ["RAZORPAY_WEBHOOK_SECRET"] = "test_webhook_secret_123"

import unittest
import json
import hmac
import hashlib

from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.database import engine, SessionLocal
from backend.app.models import Base, Business, Product, Order, PaymentEvent

client = TestClient(app)


WEBHOOK_SECRET = "test_webhook_secret_123"


def _sign(body: str, secret: str = WEBHOOK_SECRET) -> str:
    return hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()


def _build_webhook_body(event: str, order_id: str, status: str = "captured",
                        notes: dict | None = None) -> str:
    payload = {
        "event": event,
        "payload": {
            "payment": {
                "entity": {
                    "id": f"pay_{order_id}_test",
                    "order_id": order_id,
                    "status": status,
                    "amount": 10000,
                    "currency": "INR",
                    "notes": notes or {},
                }
            },
            "order": {
                "entity": {
                    "id": order_id,
                    "status": status,
                    "amount": 10000,
                    "currency": "INR",
                    "notes": notes or {},
                }
            },
        },
    }
    return json.dumps(payload)


def setup():
    db = SessionLocal()
    try:
        existing = db.query(Business).filter(Business.whatsapp_number == "gw:+3333333333").first()
        if existing:
            return

        biz = Business(name="Gateway Biz", whatsapp_number="gw:+3333333333", email="gw@test.com")
        db.add(biz)
        db.flush()

        db.add(Product(business_id=biz.id, name="GW-Product-1", price=100.0, stock=5))

        db.add(Order(
            business_id=biz.id,
            product_name="GW-Product-1",
            quantity=1,
            amount=100.0,
            customer_phone="+3",
            status="pending",
            gateway_order_id="order_test_123",
        ))
        db.commit()
    finally:
        db.close()


class GatewayWebhookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)
        setup()

    @classmethod
    def tearDownClass(cls):
        engine.dispose()

    def _get_order(self, gateway_order_id: str):
        db = SessionLocal()
        try:
            return db.query(Order).filter(Order.gateway_order_id == gateway_order_id).first()
        finally:
            db.close()

    # --- Signature verification ---

    def test_valid_signature_returns_200(self):
        body = _build_webhook_body("payment.captured", "order_test_123")
        sig = _sign(body)
        resp = client.post(
            "/payment/webhook/razorpay",
            content=body,
            headers={
                "Content-Type": "application/json",
                "X-Razorpay-Signature": sig,
            },
        )
        self.assertEqual(resp.status_code, 200)

    def test_invalid_signature_returns_403(self):
        body = _build_webhook_body("payment.captured", "order_test_123")
        resp = client.post(
            "/payment/webhook/razorpay",
            content=body,
            headers={
                "Content-Type": "application/json",
                "X-Razorpay-Signature": "invalid_sig",
            },
        )
        self.assertEqual(resp.status_code, 403)
        self.assertIn("signature", resp.text.lower())

    def test_missing_signature_returns_400(self):
        body = _build_webhook_body("payment.captured", "order_test_123")
        resp = client.post(
            "/payment/webhook/razorpay",
            content=body,
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(resp.status_code, 400)

    # --- Event handling ---

    def test_payment_captured_updates_order_to_paid(self):
        # Reset order status
        db = SessionLocal()
        try:
            o = db.query(Order).filter(Order.gateway_order_id == "order_test_123").first()
            o.status = "pending"
            db.commit()
        finally:
            db.close()

        body = _build_webhook_body("payment.captured", "order_test_123")
        sig = _sign(body)
        resp = client.post(
            "/payment/webhook/razorpay",
            content=body,
            headers={
                "Content-Type": "application/json",
                "X-Razorpay-Signature": sig,
            },
        )
        self.assertEqual(resp.status_code, 200)
        order = self._get_order("order_test_123")
        self.assertEqual(order.status, "Paid")

    def test_payment_failed_does_not_change_status(self):
        db = SessionLocal()
        try:
            o = db.query(Order).filter(Order.gateway_order_id == "order_test_123").first()
            o.status = "pending"
            db.commit()
        finally:
            db.close()

        body = _build_webhook_body("payment.failed", "order_test_123", status="failed")
        sig = _sign(body)
        resp = client.post(
            "/payment/webhook/razorpay",
            content=body,
            headers={
                "Content-Type": "application/json",
                "X-Razorpay-Signature": sig,
            },
        )
        self.assertEqual(resp.status_code, 200)
        order = self._get_order("order_test_123")
        self.assertEqual(order.status, "pending")

    def test_payment_captured_records_payment_event(self):
        db = SessionLocal()
        try:
            o = db.query(Order).filter(Order.gateway_order_id == "order_test_123").first()
            o.status = "pending"
            db.commit()
        finally:
            db.close()

        body = _build_webhook_body("payment.captured", "order_test_123")
        sig = _sign(body)
        client.post(
            "/payment/webhook/razorpay",
            content=body,
            headers={
                "Content-Type": "application/json",
                "X-Razorpay-Signature": sig,
            },
        )
        db = SessionLocal()
        try:
            evt = db.query(PaymentEvent).filter(
                PaymentEvent.status == "Paid"
            ).order_by(PaymentEvent.id.desc()).first()
            self.assertIsNotNone(evt)
        finally:
            db.close()

    def test_unknown_event_type_returns_200_but_no_change(self):
        db = SessionLocal()
        try:
            o = db.query(Order).filter(Order.gateway_order_id == "order_test_123").first()
            o.status = "pending"
            db.commit()
        finally:
            db.close()

        body = _build_webhook_body("payment.unknown", "order_test_123")
        sig = _sign(body)
        resp = client.post(
            "/payment/webhook/razorpay",
            content=body,
            headers={
                "Content-Type": "application/json",
                "X-Razorpay-Signature": sig,
            },
        )
        self.assertEqual(resp.status_code, 200)
        order = self._get_order("order_test_123")
        self.assertEqual(order.status, "pending")

    def test_nonexistent_gateway_order_id_returns_200_logs_warning(self):
        body = _build_webhook_body("payment.captured", "order_does_not_exist")
        sig = _sign(body)
        resp = client.post(
            "/payment/webhook/razorpay",
            content=body,
            headers={
                "Content-Type": "application/json",
                "X-Razorpay-Signature": sig,
            },
        )
        self.assertEqual(resp.status_code, 200)


if __name__ == "__main__":
    unittest.main()