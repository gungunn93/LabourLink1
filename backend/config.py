import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", os.getenv("JWT_SECRET_KEY", "dev-secret-change-me"))
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///labourlink_dev.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-secret-change-me")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(days=int(os.getenv("JWT_EXPIRES_DAYS", "7")))
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "uploads")
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024
    PLATFORM_FEE_PERCENT = float(os.getenv("PLATFORM_FEE_PERCENT", "5"))

    APP_ENV = os.getenv("APP_ENV", "development")
    FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")

    OTP_PROVIDER = os.getenv("OTP_PROVIDER", "dev")
    OTP_API_KEY = os.getenv("OTP_API_KEY", "")
    OTP_API_SECRET = os.getenv("OTP_API_SECRET", "")
    OTP_SENDER_ID = os.getenv("OTP_SENDER_ID", "LBLINK")
    OTP_EXPIRY_SECONDS = int(os.getenv("OTP_EXPIRY_SECONDS", "300"))
    OTP_RESEND_SECONDS = int(os.getenv("OTP_RESEND_SECONDS", "60"))
    OTP_MAX_ATTEMPTS = int(os.getenv("OTP_MAX_ATTEMPTS", "5"))

    TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
    TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
    TWILIO_FROM_NUMBER = os.getenv("TWILIO_FROM_NUMBER", "")

    MSG91_AUTH_KEY = os.getenv("MSG91_AUTH_KEY", "")
    MSG91_TEMPLATE_ID = os.getenv("MSG91_TEMPLATE_ID", "")

    PAYMENT_GATEWAY = os.getenv("PAYMENT_GATEWAY", "sandbox")
    RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID", os.getenv("PAYMENT_KEY", ""))
    RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET", os.getenv("PAYMENT_SECRET", ""))

    MAP_TILE_URL = os.getenv("MAP_CONFIG", "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png")
