"""
Orders API endpoints

Tenant-scoped order CRUD with auth protection.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from typing import Optional
from pydantic import BaseModel

from ..deps import get_current_user
from ..services.order_service import get_orders, get_order_by_order_id, create_order

router = APIRouter(prefix="/api")


class CreateOrderRequest(BaseModel):
    product_name: str
    quantity: int
    amount: float
    customer_phone: str


@router.post("/orders", status_code=201)
async def place_order(
    order_data: CreateOrderRequest, current_user: dict = Depends(get_current_user)
):
    """Create a new order for the authenticated user's business."""
    order_id = create_order(
        business_id=current_user["business_id"],
        product_name=order_data.product_name,
        quantity=order_data.quantity,
        amount=order_data.amount,
        customer_phone=order_data.customer_phone,
    )
    return {"order_id": order_id}


@router.get("/orders")
async def get_all_orders(
    request: Request,
    current_user: dict = Depends(get_current_user),
    status_filter: Optional[str] = Query(None, description="Filter by order status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
):
    """Get orders for the authenticated user's business."""
    orders = get_orders(business_id=current_user["business_id"])

    if status_filter:
        orders = [o for o in orders if o.get("status", "").lower() == status_filter.lower()]

    total = len(orders)
    start = (page - 1) * page_size
    paginated = orders[start : start + page_size]

    return {
        "orders": paginated,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total,
            "pages": (total + page_size - 1) // page_size if total > 0 else 1,
        },
    }


@router.get("/orders/{order_id}")
async def get_order(
    order_id: str, request: Request, current_user: dict = Depends(get_current_user)
):
    """Get a specific order by ID."""
    order = get_order_by_order_id(order_id)
    if not order or order.business_id != current_user["business_id"]:
        raise HTTPException(status_code=404, detail="Order not found")
    return {
        "order_id": order.order_id,
        "product": order.product_name,
        "qty": order.quantity,
        "amount": order.amount,
        "customer": order.customer_phone,
        "status": order.status,
        "payment_reference": order.payment_reference,
    }