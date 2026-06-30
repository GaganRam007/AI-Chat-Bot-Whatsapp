from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from slowapi.middleware import SlowAPIMiddleware
import os
import sys

from .utils.limiter import limiter
from .routes.webhook import router as webhook_router
from .routes.auth import router as auth_router
from .routes.orders import router as orders_router
from .routes.products import router as products_router
from .routes.payment_webhook import router as payment_webhook_router

REQUIRED_PRODUCTION_SECRETS = {
    "JWT_SECRET_KEY": "JWT_SECRET_KEY",
    "TWILIO_AUTH_TOKEN": "TWILIO_AUTH_TOKEN",
}

if os.getenv("APP_ENV", "development") == "production":
    missing = [name for name, env_key in REQUIRED_PRODUCTION_SECRETS.items()
               if not os.getenv(env_key)]
    if missing:
        print(f"FATAL: Missing required secrets in production: {', '.join(missing)}", file=sys.stderr)
        sys.exit(1)

# CORS middleware
app = FastAPI(title="Multi-Tenant API")
app.state.limiter = limiter

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Trusted host middleware for production
if os.getenv("APP_ENV", "development") == "production":
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=[".yourdomain.com"]
    )

app.add_middleware(SlowAPIMiddleware)

# Include routers
app.include_router(webhook_router)
app.include_router(auth_router)
app.include_router(orders_router)
app.include_router(products_router)
app.include_router(payment_webhook_router)

# Health check endpoint
@app.get("/health")
def health():
    """Lightweight health check endpoint."""
    return {"status": "API running"}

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
