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

# Shop information (editable)
SHOP_NAME = os.getenv("SHOP_NAME", "Style Threads Clothing")
SHOP_ADDRESS = os.getenv("SHOP_ADDRESS", "Downtown Fashion District")
GST_NUMBER = os.getenv("GST_NUMBER", "22ABCDE1234F1Z5")

# UPI payment id
UPI_ID = os.getenv("UPI_ID", "ramshop@upi")

# Twilio verification (recommended in production)
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_VALIDATE_SIGNATURE = os.getenv("TWILIO_VALIDATE_SIGNATURE", "false").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}