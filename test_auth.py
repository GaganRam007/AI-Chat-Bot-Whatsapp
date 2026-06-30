"""
Tests for authentication: login, token validity, invalid credentials.
"""
import os
import unittest
from datetime import datetime, timedelta, timezone

os.environ["APP_ENV"] = "test"

from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.database import engine, SessionLocal
from backend.app.models import Base, Business, BusinessUser
from backend.app.services.auth_service import hash_password, create_access_token, verify_password

client = TestClient(app)


def setup_test_data():
    """Create two businesses with users for isolation testing."""
    db = SessionLocal()
    try:
        existing = db.query(Business).filter(Business.whatsapp_number == "test:+1111111111").first()
        if existing:
            return

        biz_a = Business(name="Test Biz A", whatsapp_number="test:+1111111111", email="biz_a@test.com")
        biz_b = Business(name="Test Biz B", whatsapp_number="test:+2222222222", email="biz_b@test.com")
        db.add_all([biz_a, biz_b])
        db.flush()

        user_a = BusinessUser(business_id=biz_a.id, email="admin_a@test.com", hashed_password=hash_password("pass_a"), is_admin=True)
        user_b = BusinessUser(business_id=biz_b.id, email="admin_b@test.com", hashed_password=hash_password("pass_b"), is_admin=True)
        db.add_all([user_a, user_b])
        db.commit()
    finally:
        db.close()


class AuthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)
        setup_test_data()

    @classmethod
    def tearDownClass(cls):
        engine.dispose()

    def test_login_success(self):
        resp = client.post("/api/auth/login", json={"email": "admin_a@test.com", "password": "pass_a"})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("access_token", data)
        self.assertEqual(data["token_type"], "bearer")
        self.assertEqual(data["email"], "admin_a@test.com")

    def test_login_invalid_password(self):
        resp = client.post("/api/auth/login", json={"email": "admin_a@test.com", "password": "wrong"})
        self.assertEqual(resp.status_code, 401)

    def test_login_nonexistent_user(self):
        resp = client.post("/api/auth/login", json={"email": "noone@test.com", "password": "x"})
        self.assertEqual(resp.status_code, 401)

    def test_login_missing_fields(self):
        resp = client.post("/api/auth/login", json={"email": "admin_a@test.com"})
        self.assertEqual(resp.status_code, 422)

    def test_protected_route_without_token_returns_401(self):
        resp = client.get("/api/orders")
        self.assertEqual(resp.status_code, 401)

    def test_protected_route_with_valid_token(self):
        login = client.post("/api/auth/login", json={"email": "admin_a@test.com", "password": "pass_a"})
        token = login.json()["access_token"]
        resp = client.get("/api/orders", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(resp.status_code, 200)

    def test_protected_route_with_expired_token(self):
        db = SessionLocal()
        try:
            from backend.app.models import BusinessUser
            user = db.query(BusinessUser).filter(BusinessUser.email == "admin_a@test.com").first()
            user_id = str(user.id)
            biz_id = user.business_id
        finally:
            db.close()
        expired = create_access_token(
            data={"sub": user_id, "email": "admin_a@test.com", "business_id": biz_id},
            expires_delta=timedelta(seconds=-1),
        )
        resp = client.get("/api/orders", headers={"Authorization": f"Bearer {expired}"})
        self.assertEqual(resp.status_code, 401)

    def test_hash_password_verify(self):
        pw = "my-secure-password-123"
        hashed = hash_password(pw)
        self.assertTrue(verify_password(pw, hashed))
        self.assertFalse(verify_password("wrong", hashed))

if __name__ == "__main__":
    unittest.main()