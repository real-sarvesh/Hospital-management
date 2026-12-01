from flask import render_template
from pymongo.errors import PyMongoError

from app.db import check_db_connection, get_db
from app.main import main_bp

DEFAULT_DEPARTMENTS = [
    {
        "name": "Cardiology",
        "slug": "cardiology",
        "description": "Heart checkups, ECG, interventional cardiac care, and blood pressure management.",
        "icon": "❤️",
    },
    {
        "name": "Orthopedics",
        "slug": "orthopedics",
        "description": "Bone, joint, sports injury treatment, and physiotherapy consultations.",
        "icon": "🦴",
    },
    {
        "name": "Pediatrics",
        "slug": "pediatrics",
        "description": "Child health, vaccinations, growth tracking, and newborn specialist care.",
        "icon": "🩺",
    },
    {
        "name": "Dermatology",
        "slug": "dermatology",
        "description": "Skin, hair, allergy diagnostics, and clinical dermatology treatments.",
        "icon": "✨",
    },
    {
        "name": "Neurology",
        "slug": "neurology",
        "description": "Migraine, nerve disorders, stroke prevention, and neuro diagnostics.",
        "icon": "🧠",
    },
    {
        "name": "General Medicine",
        "slug": "general-medicine",
        "description": "Primary family care, fever clinic, diabetes screening, and preventive checkups.",
        "icon": "🏥",
    },
]


@main_bp.route("/")
def index():
    """Render the hospital landing page with live department/doctor counts if DB is up."""
    db_ok, _ = check_db_connection()
    departments = DEFAULT_DEPARTMENTS
    stats = {"doctors": 6, "departments": len(DEFAULT_DEPARTMENTS), "patients": "1,200+"}

    if db_ok:
        try:
            db = get_db()
            db_departments = list(db.departments.find().limit(6))
            if db_departments:
                departments = db_departments
            doctor_count = db.doctors.count_documents({"is_active": True})
            dept_count = db.departments.count_documents({})
            if doctor_count > 0:
                stats["doctors"] = doctor_count
            if dept_count > 0:
                stats["departments"] = dept_count
        except PyMongoError:
            pass

    return render_template("main/index.html", departments=departments, stats=stats, db_ok=db_ok)


@main_bp.route("/contact")
def contact():
    """Render hospital emergency contact, hours, and campus details."""
    return render_template("main/contact.html")
