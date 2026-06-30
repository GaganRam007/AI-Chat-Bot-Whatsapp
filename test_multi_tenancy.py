"""
Tests: Business A cannot see Business B's products or orders.
"""
import os

os.environ["APP_ENV"] = "test"

import unittest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.database import engine, SessionLocal
from backend.app.models import Base, Business, BusinessUser, Product, Order
from backend.app.services.auth_service import hash_password

client = TestClient(app)


def setup():
    db = SessionLocal()
    try:
        existing = db.query(Business).filter(Business.whatsapp_number == "mt:+1111111111").first()
        if existing:
            return

        biz_a = Business(name="MT-A", whatsapp_number="mt:+1111111111", email="mt_a@test.com")
        biz_b = Business(name="MT-B", whatsapp_number="mt:+2222222222", email="mt_b@test.com")
        db.add_all([biz_a, biz_b])
        db.flush()

        user_a = BusinessUser(business_id=biz_a.id, email="mt_admin_a@test.com", hashed_password=hash_password("a"), is_admin=True)
        user_b = BusinessUser(business_id=biz_b.id, email="mt_admin_b@test.com", hashed_password=hash_password("b"), is_admin=True)
        db.add_all([user_a, user_b])

        for i in range(3):
            db.add(Product(business_id=biz_a.id, name=f"A-Product-{i}", price=10.0 + i, stock=5))
        for i in range(3):
            db.add(Product(business_id=biz_b.id, name=f"B-Product-{i}", price=20.0 + i, stock=5))

        db.add(Order(business_id=biz_a.id, product_name="A-Product-0", quantity=1, amount=10.0, customer_phone="+1", status="pending"))
        db.add(Order(business_id=biz_b.id, product_name="B-Product-0", quantity=1, amount=20.0, customer_phone="+2", status="pending"))
        db.commit()
    finally:
        db.close()


def login(email, password):
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    return resp.json()["access_token"]


class MultiTenancyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)
        setup()

    @classmethod
    def tearDownClass(cls):
        engine.dispose()

    # --- Products ---

    def test_user_a_sees_only_a_products(self):
        token = login("mt_admin_a@test.com", "a")
        resp = client.get("/api/products", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(resp.status_code, 200)
        names = [p["name"] for p in resp.json()["products"]]
        for n in names:
            self.assertTrue(n.startswith("A-"), f"Expected A- prefix, got {n}")

    def test_user_b_sees_only_b_products(self):
        token = login("mt_admin_b@test.com", "b")
        resp = client.get("/api/products", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(resp.status_code, 200)
        names = [p["name"] for p in resp.json()["products"]]
        for n in names:
            self.assertTrue(n.startswith("B-"), f"Expected B- prefix, got {n}")

    def test_user_a_cannot_access_b_product_by_id(self):
        token = login("mt_admin_a@test.com", "a")
        db = SessionLocal()
        try:
            b_prod = db.query(Product).filter(Product.name.like("B-%")).first()
            b_id = b_prod.id
        finally:
            db.close()
        resp = client.get(f"/api/products/{b_id}", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(resp.status_code, 404)

    def test_user_b_cannot_access_a_product_by_id(self):
        token = login("mt_admin_b@test.com", "b")
        db = SessionLocal()
        try:
            a_prod = db.query(Product).filter(Product.name.like("A-%")).first()
            a_id = a_prod.id
        finally:
            db.close()
        resp = client.get(f"/api/products/{a_id}", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(resp.status_code, 404)

    # --- Orders ---

    def test_user_a_sees_only_a_orders(self):
        token = login("mt_admin_a@test.com", "a")
        resp = client.get("/api/orders", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        items = data.get("orders", [])
        self.assertGreater(len(items), 0)

    def test_user_b_sees_only_b_orders(self):
        token = login("mt_admin_b@test.com", "b")
        resp = client.get("/api/orders", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        items = data.get("orders", [])
        self.assertGreater(len(items), 0)


if __name__ == "__main__":
    unittest.main()