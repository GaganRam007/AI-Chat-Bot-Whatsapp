#!/usr/bin/env python3
"""Check current database state (works with multi-tenant models)."""
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

from sqlalchemy import inspect
from backend.app.database import engine, SessionLocal
from backend.app.models import Base, Business, BusinessUser, Product, Order, PaymentEvent
from backend.app.config import APP_ENV

print("=== Checking Current Database State ===\n")
print(f"APP_ENV: {APP_ENV}\n")

Base.metadata.create_all(bind=engine)
print("Tables created successfully!\n")

insp = inspect(engine)
existing_tables = insp.get_table_names()

print("=== Existing Tables ===")
for table in existing_tables:
    columns = insp.get_columns(table)
    print(f"  {table}:")
    for col in columns:
        print(f"    - {col['name']} ({col['type']})")

print("\n=== Sample Data ===")
db = SessionLocal()
try:
    businesses = db.query(Business).all()
    for b in businesses:
        print(f"\nBusiness: {b.name} (ID: {b.id}, WhatsApp: {b.whatsapp_number}, vertical: {b.vertical})")
        users = db.query(BusinessUser).filter_by(business_id=b.id).all()
        print(f"  Users ({len(users)}):")
        for u in users:
            print(f"    - {u.email} (admin: {u.is_admin})")
        products = db.query(Product).filter_by(business_id=b.id).all()
        print(f"  Products ({len(products)}):")
        for p in products:
            print(f"    - {p.name} (Rs{p.price}, stock: {p.stock})")
        orders = db.query(Order).filter_by(business_id=b.id).all()
        print(f"  Orders ({len(orders)}):")
        for o in orders:
            print(f"    - {o.order_id} ({o.product_name} x{o.quantity}, Rs{o.amount}, status: {o.status})")
finally:
    db.close()

print(f"\n=== Summary ===")
db = SessionLocal()
try:
    print(f"Total businesses: {db.query(Business).count()}")
    print(f"Total users: {db.query(BusinessUser).count()}")
    print(f"Total products: {db.query(Product).count()}")
    print(f"Total orders: {db.query(Order).count()}")
    print(f"Total payment events: {db.query(PaymentEvent).count()}")
finally:
    db.close()
