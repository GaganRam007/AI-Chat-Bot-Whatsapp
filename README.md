# Style Threads Clothing - WhatsApp AI Support & Dashboard
**Version:** Production Ready v1.0

A premium, deployment-ready customer support AI for WhatsApp, featuring a modern Single Page Application (SPA) dashboard with glassmorphic aesthetics.

## Features
- **FastAPI Backend:** Handles Twilio Webhooks instantly. Local SQLite database initialized automatically using SQLAlchemy ORM.
- **Glassmorphic Dashboard:** Built with Vanilla HTML/JS/CSS for maximum performance. Includes animations, real-time polling, currency formatting, and an elegant dark theme.
- **Automated Order Processing:** AI parses WhatsApp texts like `order 2` to create dynamic DB entries.
- **UPI Deep Linking:** Generates dynamic `upi://pay` links.
- **Invoice Generation:** Automatically confirms payments with references (`paid ORD-123 ABCD`) and generates a PDF receipt using `<reportlab>`.

## Deployment Guide
This system is ready to be hosted on any PaaS (Render, Heroku, Azure).

### 1. Requirements
Ensure you have Python 3.9+ installed.
```bash
pip install -r requirements.txt
```

*(Note: dependencies like `python-multipart`, `aiofiles`, and `fastapi[all]` are already included in requirements).*

### 2. Configuration (`.env`)
By default, the system boots as **Style Threads Clothing**. You can configure `.env`:
```
SHOP_NAME=Style Threads Clothing
SHOP_ADDRESS=Downtown Fashion District
GST_NUMBER=22ABCDE1234F1Z5
UPI_ID=stylethreads@upi
```

### 3. Initialize the Database
Before first run, populate the store inventory with initial data by running:
```bash
python setup_test_data.py
```

### 4. Running the Server
Run the production server via `uvicorn`:
```bash
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```
Then navigate to: **`http://localhost:8000/dashboard/index.html`**

### 5. Webhook Setup
Connect your Twilio WhatsApp Sandbox to the endpoint:
`https://<YOUR-DOMAIN>/webhook` using `POST`. You can use `ngrok http 8000` to expose your local port during testing.

### 6. Production Hardening (Recommended)
- **Twilio signature validation**: set `TWILIO_AUTH_TOKEN` and `TWILIO_VALIDATE_SIGNATURE=true` in your `.env`.
- **Secrets**: never commit `.env` to git; use `.env.example` as a template.
