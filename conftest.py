"""
pytest conftest: set test env vars before any test module imports the app.
"""
import os

os.environ["APP_ENV"] = "test"
os.environ["RAZORPAY_KEY_ID"] = "rzp_test_key"
os.environ["RAZORPAY_KEY_SECRET"] = "test_secret"
os.environ["RAZORPAY_WEBHOOK_SECRET"] = "test_webhook_secret_123"
