from flask import Blueprint, request, current_app
from flask_jwt_extended import create_access_token, jwt_required
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import User, WorkerProfile, EmployerProfile, Wallet, OtpInbox
from services.otp_service import issue_otp, verify_otp
from utils.responses import ok, err
from utils.authz import current_user
from utils.serialize import user_json

auth_bp = Blueprint("auth", __name__)


def _normalize_phone(phone):
    digits = "".join(ch for ch in str(phone or "") if ch.isdigit())
    return digits[-10:] if len(digits) >= 10 else digits


@auth_bp.get("/otp-config")
def otp_config():
    provider = (current_app.config.get("OTP_PROVIDER") or "dev").lower()
    return ok(
        {
            "provider": provider,
            "development": current_app.config.get("APP_ENV") == "development",
            "inbox_available": provider == "dev" and current_app.config.get("APP_ENV") == "development",
        }
    )


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    required = ["name", "email", "password", "role", "phone"]
    if any(not str(data.get(field) or "").strip() for field in required):
        return err("Name, email, phone, password and role are required")

    role = str(data["role"]).lower()
    email = str(data["email"]).strip().lower()
    phone = _normalize_phone(data.get("phone"))
    password = str(data["password"])

    if role not in ("worker", "employer"):
        return err("Invalid role")
    if len(password) < 8:
        return err("Password must be at least 8 characters")
    if len(phone) != 10:
        return err("Enter a valid 10-digit mobile number")
    if User.query.filter_by(email=email).first():
        return err("Email already registered")
    if User.query.filter_by(phone=phone).first():
        return err("Mobile number already registered")

    user = User(name=str(data["name"]).strip(), email=email, phone=phone, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    if role == "worker":
        db.session.add(
            WorkerProfile(
                user_id=user.id,
                skills=data.get("skills", ""),
                experience=int(data.get("experience", 0) or 0),
                location=data.get("location"),
                latitude=data.get("latitude"),
                longitude=data.get("longitude"),
                availability=data.get("availability", "Available"),
                preferred_area=data.get("preferred_area"),
                languages=data.get("languages", ""),
            )
        )
        db.session.add(Wallet(worker_id=user.id))
    else:
        db.session.add(
            EmployerProfile(
                user_id=user.id,
                company_name=data.get("company_name") or user.name,
                location=data.get("location"),
                latitude=data.get("latitude"),
                longitude=data.get("longitude"),
                about=data.get("about"),
                employer_type=data.get("employer_type"),
            )
        )

    try:
        meta = issue_otp(user, purpose="register")
        db.session.commit()
    except ValueError as exc:
        db.session.rollback()
        return err(str(exc), 429)
    except Exception as exc:
        db.session.rollback()
        return err(f"Could not send OTP: {exc}", 502)

    payload = {"user_id": user.id, "phone": phone, "otp_channel": meta["channel"], "expires_in": meta["expires_in"]}
    message = "Registration successful. Enter the OTP sent to your mobile number."
    if meta["channel"] == "dev-inbox":
        message = "Registration successful. Development OTP was delivered to the local OTP inbox."
    return ok(payload, message)


@auth_bp.post("/verify-otp")
def verify():
    data = request.get_json(silent=True) or {}
    user = None
    if data.get("user_id"):
        user = db.session.get(User, data.get("user_id"))
    elif data.get("phone"):
        user = User.query.filter_by(phone=_normalize_phone(data.get("phone"))).first()
    elif data.get("email"):
        user = User.query.filter_by(email=str(data.get("email")).strip().lower()).first()
    if not user:
        return err("User not found", 404)
    ok_flag, message = verify_otp(user, data.get("otp"))
    if not ok_flag:
        return err(message, 400)
    db.session.commit()
    return ok({"user_id": user.id, "verified": True}, message)


@auth_bp.post("/resend-otp")
def resend():
    data = request.get_json(silent=True) or {}
    user = None
    if data.get("user_id"):
        user = db.session.get(User, data.get("user_id"))
    elif data.get("phone"):
        user = User.query.filter_by(phone=_normalize_phone(data.get("phone"))).first()
    if not user:
        return err("User not found", 404)
    try:
        meta = issue_otp(user, purpose="resend")
        db.session.commit()
    except ValueError as exc:
        return err(str(exc), 429)
    except Exception as exc:
        db.session.rollback()
        return err(f"Could not send OTP: {exc}", 502)
    return ok({"otp_channel": meta["channel"], "expires_in": meta["expires_in"]}, "OTP resent")


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if not email or not password:
        return err("Email and password are required")
    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return err("Invalid email or password", 401)
    if not user.is_active:
        return err("Account is inactive", 403)
    if user.role != "admin" and not user.otp_verified:
        return err("Please verify your mobile OTP before logging in", 403, extra={"needs_otp": True, "user_id": user.id})
    token = create_access_token(identity=str(user.id), additional_claims={"role": user.role})
    return ok({"token": token, "user": user_json(user)}, "Login successful")


@auth_bp.get("/me")
@jwt_required()
def me():
    user = current_user()
    if not user:
        return err("User not found", 404)
    return ok(user_json(user))


@auth_bp.get("/dev/otp-inbox")
def otp_inbox():
    if current_app.config.get("APP_ENV") != "development":
        return err("Not available", 404)
    if (current_app.config.get("OTP_PROVIDER") or "dev").lower() != "dev":
        return err("OTP inbox is only enabled for OTP_PROVIDER=dev", 403)
    phone = _normalize_phone(request.args.get("phone"))
    query = OtpInbox.query.order_by(OtpInbox.created_at.desc())
    if phone:
        query = query.filter_by(phone=phone)
    items = query.limit(20).all()
    return ok(
        [
            {
                "id": item.id,
                "phone": item.phone,
                "email": item.email,
                "purpose": item.purpose,
                "otp": item.preview,
                "consumed": item.consumed,
                "created_at": item.created_at.isoformat() if item.created_at else None,
            }
            for item in items
        ]
    )
