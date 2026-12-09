import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # Set SECRET_KEY as an environment variable in real use. The fallback is
    # for local development only.
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-before-final-submission")
    DATABASE = os.path.join(BASE_DIR, "shop.db")

    # --- Authentication / session settings (from the login module) ---
    AUTH_HOME_ENDPOINT = "dashboard"          # where users land after login
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # --- Billing & Sales module settings (shown on PDF bills) ---
    SHOP_NAME = os.environ.get("SHOP_NAME", "Shri Maruthi Manure Depo")
    SHOP_ADDRESS = os.environ.get("SHOP_ADDRESS", "Alur, Hassan, Karnataka")
    SHOP_PHONE = os.environ.get("SHOP_PHONE", "")
    SHOP_GSTIN = os.environ.get("SHOP_GSTIN", "")
    # e.g. 5 for 5% GST on the bill. 0 = no tax line.
    SALES_TAX_PERCENT = float(os.environ.get("SALES_TAX_PERCENT", "0"))
