"""
Test script for WhatsApp webhook functionality
"""
import unittest

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.database import engine

client = TestClient(app)

# Test data - simulating WhatsApp messages
test_cases = [
    {
        "name": "Greeting Test",
        "data": {
            "Body": "hi",
            "From": "whatsapp:+919876543210"
        }
    },
    {
        "name": "View Menu Test",
        "data": {
            "Body": "1",
            "From": "whatsapp:+919876543210"
        }
    },
    {
        "name": "Order Test",
        "data": {
            "Body": "order 1",
            "From": "whatsapp:+919876543210"
        }
    },
    {
        "name": "Payment Test",
        "data": {
            "Body": "paid ORD12345 123456",
            "From": "whatsapp:+919876543210"
        }
    }
]

class WebhookTests(unittest.TestCase):
    """Webhook smoke tests using FastAPI TestClient (no running server required)."""

    @classmethod
    def tearDownClass(cls):
        # Prevent noisy ResourceWarnings from SQLite connections during interpreter shutdown.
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
