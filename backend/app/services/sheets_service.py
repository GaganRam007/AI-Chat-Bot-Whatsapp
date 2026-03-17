# Product Catalog Service (formerly sheets_service)
from __future__ import annotations

from ..database import SessionLocal
from ..models import Product, Order
from typing import Any, Dict, List

def get_products() -> List[Dict[str, Any]]:
    """
    Fetch products from the database.
    """
    db = SessionLocal()
    try:
        products = db.query(Product).all()
        # Return as dict to maintain compatibility with existing webhook
        return [{"id": p.id, "name": p.name, "price": p.price} for p in products]
    finally:
        db.close()


def get_orders() -> List[Dict[str, Any]]:
    """
    Fetch all orders from the database.
    """
    db = SessionLocal()
    try:
        orders = db.query(Order).all()
        return [{
            "order_id": o.order_id, 
            "product": o.product_name, 
            "qty": o.quantity, 
            "amount": o.amount, 
            "customer": o.customer_phone,
            "status": o.status
        } for o in orders]
    finally:
        db.close()
