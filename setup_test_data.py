"""
Populate test data into the database
"""
from backend.app.database import SessionLocal, engine
from backend.app.models import Base, Product, Order


def add_test_products():
    """Add sample products to database"""
    session = SessionLocal()

    existing = session.query(Product).first()
    if existing:
        print("[ok] Products already exist in database")
        session.close()
        return

    products = [
        Product(id=1, name="Classic T-Shirt", price=500, stock=100),
        Product(id=2, name="Denim Jeans", price=1200, stock=80),
        Product(id=3, name="Zip-up Hoodie", price=1500, stock=120),
        Product(id=4, name="Cotton Formal Shirt", price=800, stock=90),
        Product(id=5, name="Running Shoes", price=2500, stock=100),
    ]

    try:
        for product in products:
            session.add(product)
        session.commit()
        print(f"[ok] Added {len(products)} test products:")
        for product in products:
            print(f"   - {product.name} (Rs{product.price}) - Stock: {product.stock}")
    except Exception as error:
        print(f"[error] Error adding products: {error}")
        session.rollback()
    finally:
        session.close()


def add_test_orders():
    """Add sample orders to database"""
    session = SessionLocal()

    orders = [
        Order(id=1, order_id="ORD-MOCK-1", product_name="Classic T-Shirt", quantity=2, amount=1000, customer_phone="whatsapp:+919876543210", status="Pending"),
        Order(id=2, order_id="ORD-MOCK-2", product_name="Denim Jeans", quantity=1, amount=1200, customer_phone="whatsapp:+919876543210", status="Paid"),
    ]

    try:
        for order in orders:
            existing = session.query(Order).filter_by(id=order.id).first()
            if not existing:
                session.add(order)
        session.commit()
        if orders:
            print(f"[ok] Added {len(orders)} test orders:")
            for order in orders:
                print(f"   - Order ID: {order.order_id}, Product: {order.product_name}, Status: {order.status}")
    except Exception as error:
        print(f"[error] Error adding orders: {error}")
        session.rollback()
    finally:
        session.close()


if __name__ == "__main__":
    print("=" * 50)
    print("Database Setup - Adding Test Data")
    print("=" * 50 + "\n")

    Base.metadata.create_all(bind=engine)
    print("[ok] Database tables created\n")

    add_test_products()
    print()
    add_test_orders()

    print("\n" + "=" * 50)
    print("Setup Complete!")
    print("=" * 50)
