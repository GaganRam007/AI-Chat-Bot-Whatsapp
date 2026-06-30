"""
Populate test data into the database (multi-tenant version)
"""
from backend.app.database import SessionLocal, engine
from backend.app.models import Base, Business, BusinessUser, Product, Order
from backend.app.services.auth_service import hash_password


def add_test_business():
    """Add a demo business + admin user."""
    session = SessionLocal()
    try:
    existing = session.query(Business).filter(Business.whatsapp_number == "whatsapp:+1234567890").first()
    if existing:
        print(f"[ok] Business '{existing.name}' already exists")
        return existing

        business = Business(
            name="Style Threads Clothing",
            whatsapp_number="whatsapp:+1234567890",
            email="admin@stylethreads.com",
        )
        session.add(business)
        session.flush()

        admin = BusinessUser(
            business_id=business.id,
            email="admin@stylethreads.com",
            hashed_password=hash_password("admin123"),
            is_admin=True,
        )
        session.add(admin)
        session.commit()
        print(f"[ok] Created business: {business.name} (ID: {business.id})")
        print(f"[ok] Created admin user: admin@stylethreads.com / admin123")
        return business
    finally:
        session.close()


def add_test_products(business_id: int):
    """Add sample products scoped to a business."""
    session = SessionLocal()
    try:
        existing = session.query(Product).filter_by(business_id=business_id).first()
        if existing:
            print("[ok] Products already exist for this business")
            return

        products = [
            Product(business_id=business_id, name="Classic T-Shirt", price=500, stock=100),
            Product(business_id=business_id, name="Denim Jeans", price=1200, stock=80),
            Product(business_id=business_id, name="Zip-up Hoodie", price=1500, stock=120),
            Product(business_id=business_id, name="Cotton Formal Shirt", price=800, stock=90),
            Product(business_id=business_id, name="Running Shoes", price=2500, stock=100),
        ]
        for p in products:
            session.add(p)
        session.commit()
        print(f"[ok] Added {len(products)} test products")
        for p in products:
            print(f"   - {p.name} (Rs{p.price}) - Stock: {p.stock}")
    except Exception as e:
        print(f"[error] Error adding products: {e}")
        session.rollback()
    finally:
        session.close()


def add_test_orders(business_id: int):
    """Add sample orders scoped to a business."""
    session = SessionLocal()
    try:
        orders = [
            Order(
                business_id=business_id,
                order_id="ORD-MOCK-1",
                product_name="Classic T-Shirt",
                quantity=2,
                amount=1000,
                customer_phone="whatsapp:+919876543210",
                status="Pending",
            ),
            Order(
                business_id=business_id,
                order_id="ORD-MOCK-2",
                product_name="Denim Jeans",
                quantity=1,
                amount=1200,
                customer_phone="whatsapp:+919876543210",
                status="Paid",
            ),
        ]
        for order in orders:
            existing = session.query(Order).filter_by(order_id=order.order_id).first()
            if not existing:
                session.add(order)
        session.commit()
        print(f"[ok] Added 2 test orders")
        print("   - ORD-MOCK-1: Classic T-Shirt x2 (Pending)")
        print("   - ORD-MOCK-2: Denim Jeans x1 (Paid)")
    except Exception as e:
        print(f"[error] Error adding orders: {e}")
        session.rollback()
    finally:
        session.close()


if __name__ == "__main__":
    print("=" * 50)
    print("Database Setup - Adding Multi-Tenant Test Data")
    print("=" * 50 + "\n")

    Base.metadata.create_all(bind=engine)
    print("[ok] Database tables created\n")

    business = add_test_business()
    if business:
        print()
        add_test_products(business.id)
        print()
        add_test_orders(business.id)

    print("\n" + "=" * 50)
    print("Setup Complete!")
    print("=" * 50)