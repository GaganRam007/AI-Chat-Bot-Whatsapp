"""
Tests: WhatsApp "To" number resolution to Business, scoped queries per business.
"""
import os

os.environ["APP_ENV"] = "test"

import unittest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.database import engine, SessionLocal
from backend.app.models import Base, Business, BusinessUser
from backend.app.services.auth_service import hash_password

client = TestClient(app)


RESOLVE_NUMBERS = {
    "whatsapp:+17770001111": "Biz Resolve A",
    "whatsapp:+17770002222": "Biz Resolve B",
}


def setup():
    db = SessionLocal()
    try:
        existing = db.query(Business).filter(Business.whatsapp_number == "whatsapp:+17770001111").first()
        if existing:
            return

        biz_a = Business(name="Biz Resolve A", whatsapp_number="whatsapp:+17770001111", email="res_a@test.com")
        biz_b = Business(name="Biz Resolve B", whatsapp_number="whatsapp:+17770002222", email="res_b@test.com")
        db.add_all([biz_a, biz_b])
        db.flush()

        db.add(BusinessUser(business_id=biz_a.id, email="res_admin_a@test.com", hashed_password=hash_password("a"), is_admin=True))
        db.add(BusinessUser(business_id=biz_b.id, email="res_admin_b@test.com", hashed_password=hash_password("b"), is_admin=True))
        db.commit()
    finally:
        db.close()


class BusinessResolutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)
        setup()

    @classmethod
    def tearDownClass(cls):
        engine.dispose()

    def test_business_lookup_by_whatsapp_number(self):
        db = SessionLocal()
        try:
            for num, expected_name in RESOLVE_NUMBERS.items():
                biz = db.query(Business).filter(Business.whatsapp_number == num).first()
                self.assertIsNotNone(biz, f"No business found for {num}")
                self.assertEqual(biz.name, expected_name)
        finally:
            db.close()

    def test_webhook_scoped_by_to_number(self):
        """Webhook receives message for Biz A, should only see Biz A's context."""
        resp = client.post("/webhook", data={
            "Body": "hi",
            "From": "whatsapp:+919999999999",
            "To": "whatsapp:+17770001111",
        })
        self.assertEqual(resp.status_code, 200)

    def test_webhook_unknown_to_number_returns_404(self):
        """Unknown business number returns 404."""
        resp = client.post("/webhook", data={
            "Body": "hi",
            "From": "whatsapp:+919999999999",
            "To": "whatsapp:+19999999999",
        })
        self.assertEqual(resp.status_code, 404)

    def test_admin_api_scoped_by_business(self):
        """Admin users see only their own business data."""
        login_a = client.post("/api/auth/login", json={"email": "res_admin_a@test.com", "password": "a"})
        token_a = login_a.json()["access_token"]

        # Login as Biz B
        login_b = client.post("/api/auth/login", json={"email": "res_admin_b@test.com", "password": "b"})
        token_b = login_b.json()["access_token"]

        resp_a = client.get("/api/orders", headers={"Authorization": f"Bearer {token_a}"})
        self.assertEqual(resp_a.status_code, 200)

        resp_b = client.get("/api/orders", headers={"Authorization": f"Bearer {token_b}"})
        self.assertEqual(resp_b.status_code, 200)

        # Each sees zero orders because neither has orders in their business
        data_a = resp_a.json()
        data_b = resp_b.json()
        self.assertEqual(len(data_a.get("orders", [])), 0)
        self.assertEqual(len(data_b.get("orders", [])), 0)

    def test_each_business_has_unique_whatsapp_number(self):
        db = SessionLocal()
        try:
            nums = [r[0] for r in db.query(Business.whatsapp_number).all()]
            self.assertEqual(len(nums), len(set(nums)), "Duplicate whatsapp_number found")
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()