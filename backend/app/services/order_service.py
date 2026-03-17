"""
Order Service

Handles order creation, retrieval, and status updates.
"""
from __future__ import annotations

from ..database import SessionLocal
from ..models import Order
import time
import hashlib
import secrets
from typing import Optional

def create_order(product_name: str, quantity: int, amount: float, customer_phone: str) -> str:
    """
    Create a new order in the database.

    Returns:
        The generated public-facing `order_id` (e.g., "ORD-AB12-12345").
    """
    db = SessionLocal()
    try:
        # Generate a unique order ID
        phone_hash = hashlib.md5(customer_phone.encode()).hexdigest()[:4].upper()
        timestamp = str(int(time.time()))[-5:]
        nonce = secrets.token_hex(2).upper()
        order_id = f"ORD-{phone_hash}-{timestamp}{nonce}"
        
        new_order = Order(
            order_id=order_id,
            product_name=product_name,
            quantity=quantity,
            amount=amount,
            customer_phone=customer_phone,
            status="Pending"
        )
        db.add(new_order)
        db.commit()
        return order_id
    finally:
        db.close()


def get_orders():
    """
    Fetch all orders.
    """
    db = SessionLocal()
    try:
        orders = db.query(Order).all()
        return [{"order_id": o.order_id, "status": o.status} for o in orders]
    finally:
        db.close()

def get_order_by_order_id(order_id: str) -> Optional[Order]:
    """
    Fetch a single order by its public `order_id`.
    """
    db = SessionLocal()
    try:
        return db.query(Order).filter(Order.order_id == order_id).first()
    finally:
        db.close()

def update_order_status(order_id: str, status: str) -> bool:
    """
    Update order status in the database.
    """
    db = SessionLocal()
    try:
        order = db.query(Order).filter(Order.order_id == order_id).first()
        if order:
            order.status = status
            db.commit()
            return True
        return False
    finally:
        db.close()
