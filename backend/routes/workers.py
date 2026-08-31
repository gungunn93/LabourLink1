from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from extensions import db
from models import WorkerProfile, Wallet, WalletTransaction, Application, Job, RatingReview, User
from services.algorithms import match_score
from utils.responses import ok, err
from utils.authz import current_user, role_required
from utils.serialize import user_json, job_json, safe_iso

workers_bp = Blueprint("workers", __name__)


def _rating_breakdown(user_id):
    reviews = RatingReview.query.filter_by(reviewee_id=user_id).order_by(RatingReview.created_at.desc()).all()
    breakdown = {5: 0, 4: 0, 3: 0, 2: 0, 1: 0}
    total = 0
    for review in reviews:
        key = max(1, min(5, int(review.rating or 0)))
        breakdown[key] += 1
        total += review.rating or 0
    count = len(reviews)
    average = round(total / count, 2) if count else 0
    return reviews, {
        "average": average,
        "count": count,
        "breakdown": [{"stars": stars, "count": breakdown[stars]} for stars in (5, 4, 3, 2, 1)],
    }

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
    reviews = RatingReview.query.filter_by(reviewee_id=user.id).order_by(RatingReview.created_at.desc()).all()
    return ok(
        {
            "user": user_json(user),
            "profile": profile_data,
            "reviews": [{"rating": r.rating, "comment": r.comment, "reviewer": (db.session.get(User, r.reviewer_id).name if db.session.get(User, r.reviewer_id) else "User"), "date": safe_iso(r.created_at)} for r in reviews],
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


@workers_bp.get("/workers/<int:uid>/public")
def public_worker_profile(uid):
    user = db.session.get(User, uid)
    if not user or user.role != "worker":
        return err("Worker not found", 404)
    profile = WorkerProfile.query.filter_by(user_id=uid).first()
    reviews, rating = _rating_breakdown(uid)
    completed = Application.query.filter_by(worker_id=uid, status="Completed").count()
    return ok(
        {
            "user": {"id": user.id, "name": user.name, "role": user.role},
            "profile": {
                "skills": (profile.skills if profile else "") or "",
                "experience": (profile.experience if profile else 0) or 0,
                "location": (profile.location if profile else "") or "",
                "availability": (profile.availability if profile else "") or "",
                "languages": (profile.languages if profile else "") or "",
                "photo": (profile.photo if profile else None),
                "completed_jobs": (profile.completed_jobs if profile else 0) or completed,
            },
            "rating": rating,
            "reviews": [
                {
                    "rating": review.rating,
                    "comment": review.comment,
                    "reviewer": (db.session.get(User, review.reviewer_id).name if db.session.get(User, review.reviewer_id) else "User"),
                    "date": safe_iso(review.created_at),
                }
                for review in reviews
            ],
        }
    )
