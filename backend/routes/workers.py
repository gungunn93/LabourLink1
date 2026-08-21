from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from extensions import db
from models import WorkerProfile, Wallet, WalletTransaction, Application, Job, RatingReview
from services.algorithms import match_score
from utils.responses import ok, err
from utils.authz import current_user, role_required
from utils.serialize import user_json, job_json, safe_iso

workers_bp = Blueprint("workers", __name__)

PROFILE_FIELDS = [
    "skills", "experience", "location", "latitude", "longitude", "availability",
    "preferred_area", "languages", "photo", "document",
]


@workers_bp.get("/workers/profile")
@role_required("worker")
def profile():
    user = current_user()
    profile = WorkerProfile.query.filter_by(user_id=user.id).first()
    wallet = Wallet.query.filter_by(worker_id=user.id).first()
    profile_data = {c.name: getattr(profile, c.name) for c in profile.__table__.columns} if profile else {}
    return ok(
        {
            "user": user_json(user),
            "profile": profile_data,
            "wallet": {
                "balance": wallet.balance if wallet else 0,
                "total_earnings": wallet.total_earnings if wallet else 0,
                "pending": wallet.pending if wallet else 0,
            },
        }
    )


@workers_bp.put("/workers/profile")
@role_required("worker")
def update_profile():
    profile = WorkerProfile.query.filter_by(user_id=current_user().id).first()
    if not profile:
        profile = WorkerProfile(user_id=current_user().id)
        db.session.add(profile)
    data = request.get_json(silent=True) or {}
    if "name" in data:
        current_user().name = data["name"]
    for field in PROFILE_FIELDS:
        if field in data:
            setattr(profile, field, data[field])
    db.session.commit()
    return ok({}, "Profile updated")


@workers_bp.get("/workers/jobs")
@role_required("worker")
def recommended():
    profile = WorkerProfile.query.filter_by(user_id=current_user().id).first()
    if not profile:
        return err("Worker profile not found", 404)
    jobs = Job.query.filter_by(status="Open").all()
    scored = []
    for job in jobs:
        try:
            score, _ = match_score(profile, job)
        except Exception:
            score = 0
        scored.append((score, job))
    scored.sort(key=lambda item: item[0], reverse=True)
    return ok([job_json(job, current_user()) | {"match_score": score} for score, job in scored])


@workers_bp.get("/workers/applications")
@role_required("worker")
def apps():
    applications = Application.query.filter_by(worker_id=current_user().id).order_by(Application.applied_at.desc()).all()
    result = []
    for application in applications:
        job = db.session.get(Job, application.job_id)
        result.append(
            {
                "id": application.id,
                "job": job_json(job) if job else {},
                "status": application.status,
                "agreed_wage": application.agreed_wage,
                "applied_at": safe_iso(application.applied_at),
            }
        )
    return ok(result)


@workers_bp.get("/workers/assigned")
@role_required("worker")
def assigned():
    applications = Application.query.filter(
        Application.worker_id == current_user().id,
        Application.status.in_(["Accepted", "Assigned", "Ongoing", "Completed"]),
    ).all()
    return ok(
        [
            {
                "id": a.id,
                "status": a.status,
                "agreed_wage": a.agreed_wage,
                "job": job_json(db.session.get(Job, a.job_id), current_user()),
            }
            for a in applications
        ]
    )


@workers_bp.get("/workers/earnings")
@role_required("worker")
def earnings():
    wallet = Wallet.query.filter_by(worker_id=current_user().id).first()
    if not wallet:
        return ok({"wallet": {"balance": 0, "total_earnings": 0, "pending": 0}, "transactions": []})
    transactions = WalletTransaction.query.filter_by(wallet_id=wallet.id).order_by(WalletTransaction.created_at.desc()).all()
    return ok(
        {
            "wallet": {"balance": wallet.balance, "total_earnings": wallet.total_earnings, "pending": wallet.pending},
            "transactions": [
                {"amount": t.amount, "kind": t.kind, "description": t.description, "date": safe_iso(t.created_at)}
                for t in transactions
            ],
        }
    )
