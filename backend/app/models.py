"""
Database models for the multi-tenant application.
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base
from datetime import datetime, timezone


class Business(Base):
    """
    Represents a business that uses the platform.
    Each business has its own data and can have multiple users.
    """
    __tablename__ = "businesses"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    whatsapp_number = Column(String, unique=True, index=True)
    email = Column(String, unique=True)
    vertical = Column(String, default="retail")
    payment_mode = Column(String, default="honor")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    users = relationship("BusinessUser", back_populates="business")
    products = relationship("Product", back_populates="business")
    orders = relationship("Order", back_populates="business")


class BusinessUser(Base):
    """
    User of a business. Each user is associated with exactly one business.
    """
    __tablename__ = "business_users"

    id = Column(Integer, primary_key=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id"), index=True)
    email = Column(String, unique=True)
    hashed_password = Column(String)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    business = relationship("Business", back_populates="users")


class Product(Base):
    """
    Product model, now properly scoped to businesses.
    """
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id"), index=True)
    name = Column(String, index=True)
    price = Column(Float)
    stock = Column(Integer, default=0)
    
    # Relationships
    business = relationship("Business", back_populates="products")


class Order(Base):
    """
    Order model, scoped to businesses and gateway payment updates.
    """
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id"), index=True)
    order_id = Column(String, unique=True, index=True)
    product_name = Column(String)
    quantity = Column(Integer)
    amount = Column(Float)
    customer_phone = Column(String)
    status = Column(String, default="Pending")
    payment_reference = Column(String, nullable=True)
    gateway_order_id = Column(String, nullable=True)
    payment_link = Column(String, nullable=True)
    scheduled_for = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    business = relationship("Business", back_populates="orders")


class PaymentEvent(Base):
    """
    Payment event tracking for webhook-based payment confirmations.
    """
    __tablename__ = "payment_events"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String, unique=True, index=True)
    business_id = Column(Integer, ForeignKey("businesses.id"), index=True)
    status = Column(String)  # "Pending", "Paid", "Failed"
    webhook_payload = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    confirmed_at = Column(DateTime, nullable=True)
