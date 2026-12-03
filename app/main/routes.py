from flask import render_template
from pymongo.errors import PyMongoError

from app.db import check_db_connection, get_db
from app.main import main_bp

DEFAULT_DEPARTMENTS = [
    {
        "name": "Cardiology",
        "slug": "cardiology",
        "description": "Heart checkups, ECG, interventional cardiac care, and blood pressure management.",
    },
    {
        "name": "Orthopedics",
        "slug": "orthopedics",
        "description": "Bone, joint, sports injury treatment, and physiotherapy consultations.",
    },
    {
        "name": "Pediatrics",
        "slug": "pediatrics",
        "description": "Child health, vaccinations, growth tracking, and newborn specialist care.",
    },
    {
        "name": "Dermatology",
        "slug": "dermatology",
        "description": "Skin, hair, allergy diagnostics, and clinical dermatology treatments.",
    },
    {
        "name": "Neurology",
        "slug": "neurology",
        "description": "Migraine, nerve disorders, stroke prevention, and neuro diagnostics.",
    },
    {
        "name": "General Medicine",
        "slug": "general-medicine",
        "description": "Primary family care, fever clinic, diabetes screening, and preventive checkups.",
    },
]


@main_bp.route("/")
def index():
    """Render Starc Hospital homepage with live departments, featured doctors, and counts."""
    db_ok, _ = check_db_connection()
    departments = DEFAULT_DEPARTMENTS
    all_departments = DEFAULT_DEPARTMENTS
    featured_doctors = []
    stats = {"doctors": 40, "departments": 10}

    if db_ok:
        try:
            db = get_db()
            db_departments = list(db.departments.find().sort("name", 1))
            if db_departments:
                all_departments = db_departments
                departments = db_departments[:6]
            featured_doctors = list(
                db.doctors.find({"is_active": True}).sort("experience_years", -1).limit(4)
            )
            doctor_count = db.doctors.count_documents({"is_active": True})
            dept_count = db.departments.count_documents({})
            if doctor_count > 0:
                stats["doctors"] = doctor_count
            if dept_count > 0:
                stats["departments"] = dept_count
        except PyMongoError:
            pass

    return render_template(
        "main/index.html",
        departments=departments,
        all_departments=all_departments,
        featured_doctors=featured_doctors,
        stats=stats,
        db_ok=db_ok,
    )


@main_bp.route("/contact")
def contact():
    """Render hospital emergency contact, hours, and campus details."""
    return render_template("main/contact.html")
