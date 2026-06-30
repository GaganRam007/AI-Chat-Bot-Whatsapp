"""
Test script for WhatsApp webhook functionality
"""
import os

os.environ["APP_ENV"] = "test"

import unittest

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.database import engine, SessionLocal
from backend.app.models import Base, Business

client = TestClient(app)

# Test data - simulating WhatsApp messages
test_cases = [
    {
        "name": "Greeting Test",
        "data": {
            "Body": "hi",
            "From": "whatsapp:+919876543210",
            "To": "whatsapp:+15550001111"
        }
    },
    {
        "name": "View Menu Test",
        "data": {
            "Body": "1",
            "From": "whatsapp:+919876543210",
            "To": "whatsapp:+15550001111"
        }
    },
    {
        "name": "Order Test",
        "data": {
            "Body": "order 1",
            "From": "whatsapp:+919876543210",
            "To": "whatsapp:+15550001111"
        }
    },
]


class WebhookTests(unittest.TestCase):
    """Webhook smoke tests using FastAPI TestClient (no running server required)."""

    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            existing = db.query(Business).filter(Business.whatsapp_number == "whatsapp:+15550001111").first()
            if not existing:
                biz = Business(name="Test Shop", whatsapp_number="whatsapp:+15550001111", email="test@shop.com")
                db.add(biz)
                db.flush()
                from backend.app.models import Product
                db.add(Product(business_id=biz.id, name="Test T-Shirt", price=499, stock=50))
                db.add(Product(business_id=biz.id, name="Test Jeans", price=1299, stock=30))
                db.commit()
        finally:
            db.close()

    @classmethod
    def tearDownClass(cls):
        engine.dispose()

    def test_root_redirects(self):
        resp = client.get("/", follow_redirects=False)
        self.assertIn(resp.status_code, (301, 302, 307, 308))

    def test_health(self):
        resp = client.get("/health")
        self.assertEqual(resp.status_code, 200)
        self.assertIsInstance(resp.json(), dict)

    def test_webhook_cases(self):
        for case in test_cases:
            with self.subTest(case=case["name"]):
                resp = client.post("/webhook", data=case["data"])
                self.assertEqual(resp.status_code, 200)
                # Twilio expects an XML response body.
                self.assertIn("<Response>", resp.text)


if __name__ == "__main__":
    unittest.main()