"""
Configuration file

This loads settings from environment variables.
Shop owners can modify values in the .env file
without changing code.
"""
from __future__ import annotations

from dotenv import load_dotenv
import os

# Get the parent directory (project root where .env is located)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ENV_FILE = os.path.join(BASE_DIR, '.env')

# Load environment variables from .env file
load_dotenv(ENV_FILE)

# App environment (must be defined first, referenced by other configs)
APP_ENV = os.getenv("APP_ENV", "development")

# Shop information (editable)
SHOP_NAME = os.getenv("SHOP_NAME", "Style Threads Clothing")
SHOP_ADDRESS = os.getenv("SHOP_ADDRESS", "Downtown Fashion District")
GST_NUMBER = os.getenv("GST_NUMBER", "22ABCDE1234F1Z5")
UPI_ID = os.getenv("UPI_ID", "ramshop@upi")

# Twilio verification (MANDATORY in production)
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
# Default to True in production, False in development for local testing
TWILIO_VALIDATE_SIGNATURE = os.getenv("TWILIO_VALIDATE_SIGNATURE", "false" if APP_ENV == "development" else "true").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}

# JWT configuration
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")
JWT_ALGORITHM = "HS256"
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Rate limiting
RATE_LIMIT_DEFAULT = os.getenv("RATE_LIMIT_DEFAULT", "100/minute")

# Payment gateway configuration
RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET", "")
RAZORPAY_WEBHOOK_SECRET = os.getenv("RAZORPAY_WEBHOOK_SECRET", "")
PAYMENT_GATEWAY_KEY_SECRET = os.getenv("PAYMENT_GATEWAY_KEY_SECRET", "")
