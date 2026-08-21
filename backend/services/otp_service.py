import secrets
from datetime import datetime, timedelta

import requests
from flask import current_app
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db
from models import User, OtpInbox


def _settings():
    cfg = current_app.config
    return {
        "provider": (cfg.get("OTP_PROVIDER") or "dev").lower(),
        "expiry": int(cfg.get("OTP_EXPIRY_SECONDS", 300)),
        "resend": int(cfg.get("OTP_RESEND_SECONDS", 60)),
        "max_attempts": int(cfg.get("OTP_MAX_ATTEMPTS", 5)),
    }


def generate_otp():
    return f"{secrets.randbelow(900000) + 100000}"


def can_resend(user):
    settings = _settings()
    if not user.otp_last_sent_at:
        return True, 0
    elapsed = (datetime.utcnow() - user.otp_last_sent_at).total_seconds()
    wait = settings["resend"] - elapsed
    return wait <= 0, max(0, int(wait))


def issue_otp(user, purpose="verify"):
    settings = _settings()
    allowed, wait = can_resend(user)
    if not allowed:
        raise ValueError(f"Please wait {wait} seconds before requesting another OTP")

    code = generate_otp()
    user.otp = generate_password_hash(code)
    user.otp_expires_at = datetime.utcnow() + timedelta(seconds=settings["expiry"])
    user.otp_last_sent_at = datetime.utcnow()
    user.otp_attempts = 0

    provider = settings["provider"]
    delivered = False
    channel = provider

    if provider == "twilio":
        delivered = _send_twilio(user.phone, code)
    elif provider == "msg91":
        delivered = _send_msg91(user.phone, code)
    elif provider == "dev":
        inbox = OtpInbox(
            phone=user.phone,
            email=user.email,
            purpose=purpose,
            preview=code,
            consumed=False,
        )
        db.session.add(inbox)
        delivered = True
        channel = "dev-inbox"
    else:
        raise ValueError("Unknown OTP_PROVIDER. Use dev, twilio, or msg91.")

    if not delivered:
        raise RuntimeError("OTP provider failed to send the message")

    return {"channel": channel, "expires_in": settings["expiry"]}


def verify_otp(user, code):
    settings = _settings()
    code = str(code or "").strip()
    if not code or not user.otp:
        return False, "OTP is required"

    if user.otp_expires_at and datetime.utcnow() > user.otp_expires_at:
        return False, "OTP has expired. Please request a new one."

    attempts = user.otp_attempts or 0
    if attempts >= settings["max_attempts"]:
        return False, "Too many incorrect attempts. Request a new OTP."

    if not check_password_hash(user.otp, code):
        user.otp_attempts = attempts + 1
        db.session.commit()
        return False, "Incorrect OTP"

    user.otp = None
    user.otp_expires_at = None
    user.otp_attempts = 0
    user.otp_verified = True
    user.phone_verified = True

    OtpInbox.query.filter_by(email=user.email, consumed=False).update({"consumed": True})
    return True, "OTP verified"


def _send_twilio(phone, code):
    sid = current_app.config.get("TWILIO_ACCOUNT_SID")
    token = current_app.config.get("TWILIO_AUTH_TOKEN")
    sender = current_app.config.get("TWILIO_FROM_NUMBER")
    if not all([sid, token, sender, phone]):
        raise RuntimeError("Twilio credentials or phone number are missing")
    url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
    response = requests.post(
        url,
        data={"To": _e164(phone), "From": sender, "Body": f"LabourLink OTP: {code}. Valid for 5 minutes."},
        auth=(sid, token),
        timeout=15,
    )
    if response.status_code >= 400:
        raise RuntimeError(response.text)
    return True


def _send_msg91(phone, code):
    key = current_app.config.get("MSG91_AUTH_KEY") or current_app.config.get("OTP_API_KEY")
    template = current_app.config.get("MSG91_TEMPLATE_ID")
    if not key or not phone:
        raise RuntimeError("MSG91 credentials or phone number are missing")
    payload = {
        "template_id": template,
        "short_url": "0",
        "recipients": [{"mobiles": _e164(phone).replace("+", ""), "otp": code}],
    }
    response = requests.post(
        "https://control.msg91.com/api/v5/flow/",
        json=payload,
        headers={"authkey": key, "Content-Type": "application/json"},
        timeout=15,
    )
    if response.status_code >= 400:
        raise RuntimeError(response.text)
    return True


def _e164(phone):
    digits = "".join(ch for ch in str(phone) if ch.isdigit())
    if len(digits) == 10:
        return f"+91{digits}"
    if not str(phone).startswith("+"):
        return f"+{digits}"
    return str(phone)
