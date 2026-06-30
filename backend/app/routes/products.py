"""
Products API endpoints

Tenant-scoped product CRUD with auth protection.
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from typing import Optional
from pydantic import BaseModel

from ..deps import get_current_user
from ..services.product_service import get_products, get_product_by_id, create_product

router = APIRouter(prefix="/api")


class CreateProductRequest(BaseModel):
    name: str
    price: float
    stock: int = 0


@router.get("/products")
async def list_products(
    request: Request, current_user: dict = Depends(get_current_user)
):
    """Get all products for the authenticated user's business."""
    products = get_products(business_id=current_user["business_id"])
    return {"products": products}


@router.post("/products", status_code=201)
async def add_product(
    product_data: CreateProductRequest, current_user: dict = Depends(get_current_user)
):
    """Create a new product for the authenticated user's business."""
    product_id = create_product(
        name=product_data.name,
        price=product_data.price,
        stock=product_data.stock,
        business_id=current_user["business_id"],
    )
    return {"id": product_id, "name": product_data.name, "price": product_data.price, "stock": product_data.stock}


@router.get("/products/{product_id}")
async def get_product(
    product_id: int, request: Request, current_user: dict = Depends(get_current_user)
):
    """Get a specific product by ID."""
    product = get_product_by_id(product_id, business_id=current_user["business_id"])
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product