from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from extensions import db
from models import EmployerProfile, Job
from utils.responses import ok, err
from utils.authz import current_user, role_required
from utils.serialize import user_json, job_json

employers_bp = Blueprint("employers", __name__)
FIELDS = ["company_name", "location", "latitude", "longitude", "about", "employer_type", "logo"]


@employers_bp.get("/employers/jobs")
@role_required("employer")
def jobs():
    jobs_list = Job.query.filter_by(employer_id=current_user().id).order_by(Job.created_at.desc()).all()
    return ok([job_json(job) for job in jobs_list])


@employers_bp.get("/employers/profile")
@role_required("employer")
def profile():
    user = current_user()
    profile = EmployerProfile.query.filter_by(user_id=user.id).first()
    profile_data = {c.name: getattr(profile, c.name) for c in profile.__table__.columns} if profile else {}
    return ok({"user": user_json(user), "profile": profile_data})


@employers_bp.put("/employers/profile")
@role_required("employer")
def update_profile():
    profile = EmployerProfile.query.filter_by(user_id=current_user().id).first()
    if not profile:
        profile = EmployerProfile(user_id=current_user().id)
        db.session.add(profile)
    data = request.get_json(silent=True) or {}
    if "name" in data:
        current_user().name = data["name"]
    for field in FIELDS:
        if field in data:
            setattr(profile, field, data[field])
    db.session.commit()
    return ok({}, "Profile updated")
