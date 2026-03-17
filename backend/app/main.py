"""
FastAPI application entrypoint.

Exposes:
- `/webhook`: Twilio WhatsApp webhook (TwiML XML)
- `/api/products`: Products list for the dashboard
- `/api/orders`: Orders list for the dashboard
- `/dashboard/*`: Static SPA assets
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
import os

app = FastAPI(title="Style Threads API")

# Import webhook router and services
from .routes import webhook
from .services.sheets_service import get_products, get_orders

# Include routes
app.include_router(webhook.router)

# Provide API endpoints for the dashboard
@app.get("/api/products")
def api_get_products():
    """Return the product catalog for the admin dashboard."""
    return get_products()

@app.get("/api/orders")
def api_get_orders():
    """Return recent orders for the admin dashboard."""
    return get_orders()

# Health check endpoint
@app.get("/health")
def health():
    """Lightweight health check endpoint."""
    return {"status": "Shop automation running"}

# Serve the frontend dashboard
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
frontend_dir = os.path.join(project_root, "dashboard")
if os.path.exists(frontend_dir):
    app.mount("/dashboard", StaticFiles(directory=frontend_dir, html=True), name="dashboard")

# Redirect root to dashboard
@app.get("/")
def home():
    """Redirect root traffic to the dashboard."""
    return RedirectResponse(url="/dashboard/index.html")

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    """Initialize database on app startup"""
    try:
        from .database import engine
        from .models import Base
        Base.metadata.create_all(bind=engine)
    except Exception as e:
        print(f"Database initialization error: {e}")
