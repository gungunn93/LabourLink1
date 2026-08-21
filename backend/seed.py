from models import User, WorkerProfile, EmployerProfile, Job, JobCategory, Wallet
from extensions import db


def seed_demo_data():
    if User.query.filter_by(email="worker@labourlink.local").first():
        return

    painting = JobCategory.query.filter_by(name="Painting").first()
    plumbing = JobCategory.query.filter_by(name="Plumbing").first()
    electrical = JobCategory.query.filter_by(name="Electrical").first()

    worker = User(
        name="Asha Worker",
        email="worker@labourlink.local",
        phone="9000000001",
        role="worker",
        otp_verified=True,
        phone_verified=True,
    )
    worker.set_password("Worker@123")
    db.session.add(worker)
    db.session.flush()
    db.session.add(
        WorkerProfile(
            user_id=worker.id,
            skills="painting,plumbing,cleaning",
            experience=4,
            location="Nagpur",
            latitude=21.1458,
            longitude=79.0882,
            availability="Available",
            languages="Hindi, English, Marathi",
        )
    )
    db.session.add(Wallet(worker_id=worker.id, balance=0, total_earnings=0, pending=0))

    employer = User(
        name="Rahul Employer",
        email="employer@labourlink.local",
        phone="9000000002",
        role="employer",
        otp_verified=True,
        phone_verified=True,
    )
    employer.set_password("Employer@123")
    db.session.add(employer)
    db.session.flush()
    db.session.add(
        EmployerProfile(
            user_id=employer.id,
            company_name="Rahul Homes",
            location="Nagpur",
            latitude=21.1498,
            longitude=79.0802,
            about="Residential repairs and painting jobs across Nagpur.",
            employer_type="Individual",
        )
    )

    jobs = [
        Job(
            employer_id=employer.id,
            category_id=painting.id if painting else None,
            title="Interior wall painting - 2BHK",
            description="Paint living room and two bedrooms. Primer plus two coats of emulsion. Materials provided.",
            location="Dharampeth, Nagpur",
            latitude=21.1430,
            longitude=79.0640,
            wage=1200,
            payment_type="daily",
            required_workers=1,
            job_date="2026-08-22",
            duration="2 days",
            deadline="2026-08-25",
            required_skills="painting",
            experience_required=1,
            is_negotiable=True,
            status="Open",
        ),
        Job(
            employer_id=employer.id,
            category_id=plumbing.id if plumbing else None,
            title="Kitchen tap and drain repair",
            description="Replace leaking tap, inspect drain blockage, and test water pressure.",
            location="Civil Lines, Nagpur",
            latitude=21.1530,
            longitude=79.0760,
            wage=800,
            payment_type="fixed",
            required_workers=1,
            job_date="2026-08-21",
            duration="4 hours",
            deadline="2026-08-23",
            required_skills="plumbing",
            experience_required=2,
            is_negotiable=True,
            status="Open",
        ),
        Job(
            employer_id=employer.id,
            category_id=electrical.id if electrical else None,
            title="Fan installation and wiring check",
            description="Install two ceiling fans and check bedroom switchboard wiring.",
            location="Wardha Road, Nagpur",
            latitude=21.1100,
            longitude=79.0700,
            wage=950,
            payment_type="fixed",
            required_workers=1,
            job_date="2026-08-24",
            duration="1 day",
            deadline="2026-08-26",
            required_skills="electrical",
            experience_required=1,
            is_negotiable=True,
            status="Open",
        ),
    ]
    db.session.add_all(jobs)
    db.session.commit()
