# Multi-Tenant WhatsApp AI Commerce Platform

A production-ready, multi-tenant WhatsApp commerce platform with a glassmorphic dashboard, payment gateway integration, role-based admin authentication, vertical-specific message flows (retail, appointments), and full webhook security.

## Features

- **Multi-Tenant Architecture** — Each business gets its own isolated data scope (products, orders, users, WhatsApp number).
- **FastAPI Backend** — Handles Twilio webhooks with mandatory signature validation in production.
- **JWT Dashboard Auth** — Login overlay with `Bearer` token stored in `localStorage`, auto-redirect on 401.
- **Payment Gateway Integration** — Razorpay webhook with HMAC-SHA256 verification, Order + PaymentEvent tracking.
- **Vertical-Specific Flows** — `retail` (catalog, order, track, paid) and `appointments` (book, cancel, list) — extensible via `backend/app/verticals/`.
- **Rate Limiting** — SlowAPI enforced on webhook (30/min), login (20/min), API endpoints (100/min).
- **Automated Order Processing** — WhatsApp messages like `order 2` create dynamic DB entries with UPI payment links.
- **Invoice Generation** — PDF receipts via reportlab after payment confirmation.
- **Encryption at Rest** — `SecretEncryption` class using Fernet/PBKDF2 for payment gateway secrets.

## Quick Start

### 1. Install

```bash
pip install -r requirements.txt
```

### 2. Configure `.env`

Copy `.env.example` to `.env` and fill in your values:

```env
# Required for production
JWT_SECRET_KEY=your-secret-key-change-me
TWILIO_AUTH_TOKEN=your-twilio-auth-token
TWILIO_VALIDATE_SIGNATURE=true

# Payment gateway (optional)
RAZORPAY_KEY_ID=rzp_live_xxxxxxxx
RAZORPAY_KEY_SECRET=xxxxx
RAZORPAY_WEBHOOK_SECRET=xxxxx

# App mode
APP_ENV=development   # change to "production" in production
```

### 3. Initialize the Database

```bash
python setup_test_data.py
```

This creates a demo business (Style Threads Clothing), admin user, products, and sample orders.

### 4. Run

```bash
uvicorn backend.app.main:app --reload
```

Dashboard: **http://localhost:8000/dashboard/index.html**  
Login: `admin@stylethreads.com` / `admin123`

## Multi-Tenant Setup

Each tenant (business) has:
- A unique WhatsApp number (`Business.whatsapp_number`)
- Its own admin users (`BusinessUser` with `business_id`)
- Its own products, orders, and payment events (all scoped by `business_id`)

### Adding a New Tenant

```python
from backend.app.database import SessionLocal
from backend.app.models import Business, BusinessUser
from backend.app.services.auth_service import hash_password

db = SessionLocal()
biz = Business(name="My Shop", whatsapp_number="whatsapp:+15550001234", email="admin@myshop.com")
db.add(biz)
db.flush()
user = BusinessUser(business_id=biz.id, email="admin@myshop.com",
                    hashed_password=hash_password("securepass"), is_admin=True)
db.add(user)
db.commit()
```

Set `biz.vertical = "appointments"` for appointment-booking flow, or `biz.payment_mode = "gateway"` to disable honor-system "paid" messages.

## Verticals (Message Flows)

Businesses can be assigned a vertical that controls their WhatsApp message flow:

| Vertical | Commands | Use Case |
|---|---|---|
| `retail` (default) | `hi`, `1` (catalog), `order <id>`, `track <id>`, `paid <id>` | Clothing, electronics, general retail |
| `appointments` | `hi`, `1` (book), `2` (my appointments), `cancel <id>`, `reschedule <id>` | Salons, clinics, tutors |

To add a new vertical, create a handler in `backend/app/verticals/` and register it in `__init__.py`.

## API Endpoints

| Method | Path | Auth | Rate Limit | Description |
|---|---|---|---|---|
| POST | `/webhook` | Twilio signature | 30/min | WhatsApp webhook (business resolved by `To` field) |
| POST | `/api/auth/login` | None | 20/min | Returns JWT access token |
| GET | `/api/orders` | JWT | 100/min | Business-scoped orders (paginated, filterable) |
| GET | `/api/orders/{id}` | JWT | 100/min | Single order detail |
| GET | `/api/products` | JWT | 100/min | Business-scoped products |
| GET | `/api/products/{id}` | JWT | 100/min | Single product detail |
| POST | `/payment/webhook/razorpay` | HMAC-SHA256 | 100/min | Razorpay payment confirmation webhook |
| GET | `/health` | None | — | Health check |

## Webhook Security

- **Twilio**: Mandatory signature validation via `X-Twilio-Signature`. Skipped in `development`/`test` environments.
- **Razorpay**: HMAC-SHA256 verification via `X-Razorpay-Signature`. Always enforced.
- **Production startup**: Refuses to boot if `JWT_SECRET_KEY` or `TWILIO_AUTH_TOKEN` are empty.

## Testing

```bash
pytest test_*.py -v
```

Test files:
- `test_main.py` — Dashboard mounts, health endpoint
- `test_webhook.py` — Webhook returns TwiML
- `test_auth.py` — Login, token expiry, invalid credentials
- `test_multi_tenancy.py` — Business A cannot see Business B's data
- `test_gateway_webhook.py` — Razorpay signature verification + order status updates
- `test_business_resolution.py` — WhatsApp number → Business lookup

Use a separate `test_shop.db` (automatically used when `APP_ENV=test`).

## Production Checklist

- [ ] Set `APP_ENV=production` in `.env`
- [ ] Generate a strong `JWT_SECRET_KEY` (`openssl rand -hex 32`)
- [ ] Set `TWILIO_AUTH_TOKEN` and `TWILIO_VALIDATE_SIGNATURE=true`
- [ ] Configure `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`
- [ ] Generate `ENCRYPTION_MASTER_KEY` (Fernet key)
- [ ] Delete old `shop.db` and re-run `python setup_test_data.py`
- [ ] Harden `TrustedHostMiddleware` with your actual domain
- [ ] Review `.env` is in `.gitignore`
