"""
Product Service

Handles CRUD operations for products, scoped by business_id.
Replaces sheets_service.py with proper multi-tenant support.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..database import SessionLocal
from ..models import Product


def get_products(business_id: int = None) -> List[Dict[str, Any]]:
    """
    Fetch products from the database, optionally scoped to a business.
    
    Args:
        business_id: If provided, only return products for this business.
    
    Returns:
        List of product dicts with id, name, price, stock fields.
    """
    db = SessionLocal()
    try:
        query = db.query(Product)
        if business_id is not None:
            query = query.filter(Product.business_id == business_id)
        products = query.all()
        return [{"id": p.id, "name": p.name, "price": p.price, "stock": p.stock} for p in products]
    finally:
        db.close()


def get_product_by_id(product_id: int, business_id: int = None) -> Optional[Dict[str, Any]]:
    """
    Fetch a single product by ID, optionally scoped to a business.
    """
    db = SessionLocal()
    try:
        query = db.query(Product).filter(Product.id == product_id)
        if business_id is not None:
            query = query.filter(Product.business_id == business_id)
        product = query.first()
        if product:
            return {"id": product.id, "name": product.name, "price": product.price, "stock": product.stock}
        return None
    finally:
        db.close()


def create_product(name: str, price: float, stock: int = 0, business_id: int = None) -> int:
    """
    Create a new product.
    
    Args:
        name: Product name
        price: Product price
        stock: Initial stock count
        business_id: Business to scope the product under
        
    Returns:
        The new product's ID
    """
    db = SessionLocal()
    try:
        product = Product(
            name=name,
            price=price,
            stock=stock,
            business_id=business_id,
        )
        db.add(product)
        db.commit()
        db.refresh(product)
        return product.id
    finally:
        db.close()


def update_product(product_id: int, update_data: dict, business_id: int = None) -> bool:
    """
    Update a product.
    
    Args:
        product_id: ID of the product to update
        update_data: Dict of fields to update (name, price, stock)
        business_id: Required to scope the update
        
    Returns:
        True if successful, False if product not found
    """
    db = SessionLocal()
    try:
        query = db.query(Product).filter(Product.id == product_id)
        if business_id is not None:
            query = query.filter(Product.business_id == business_id)
        product = query.first()
        if not product:
            return False
        for key, value in update_data.items():
            if hasattr(product, key):
                setattr(product, key, value)
        db.commit()
        return True
    finally:
        db.close()


def delete_product(product_id: int, business_id: int = None) -> bool:
    """
    Delete a product.
    
    Args:
        product_id: ID of the product to delete
        business_id: Required to scope the deletion
        
    Returns:
        True if successful, False if product not found
    """
    db = SessionLocal()
    try:
        query = db.query(Product).filter(Product.id == product_id)
        if business_id is not None:
            query = query.filter(Product.business_id == business_id)
        product = query.first()
        if not product:
            return False
        db.delete(product)
        db.commit()
        return True
    finally:
        db.close()