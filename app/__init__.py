from flask import Flask, session, url_for
from bson import ObjectId
from bson.errors import InvalidId
from pymongo.errors import PyMongoError

from app.config import Config
from app.db import ensure_indexes, get_db

FEMALE_DOCTOR_FIRST_NAMES = {
    "meera", "priya", "kavita", "sneha", "anjali", "neha", "ritu", "pooja",
    "divya", "nandini", "shreya", "tanvi", "aisha", "shalini", "pallavi",
    "neelam", "rekha", "swati", "lata", "simran", "priyanka", "aditi", "ananya",
}


def doctor_photo_url(doctor_name: str) -> str:
    """Return a matching realistic portrait image path for a doctor's name."""
    cleaned = (doctor_name or "").replace("Dr.", "").strip().lower()
    first = cleaned.split()[0] if cleaned else ""
    idx = (sum(ord(ch) for ch in cleaned) % 2) + 1
    prefix = "doctor-female" if first in FEMALE_DOCTOR_FIRST_NAMES else "doctor-male"
    return url_for("static", filename=f"images/{prefix}-{idx}.jpg")


def create_app(config_class=Config) -> Flask:
    """Create and configure the Flask application with all team blueprints."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    with app.app_context():
        ensure_indexes()

    # Register blueprints (one module per teammate)
    from app.main import main_bp
    from app.auth import auth_bp
    from app.doctors import doctors_bp
    from app.appointments import appointments_bp
    from app.admin import admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(doctors_bp, url_prefix="/doctors")
    app.register_blueprint(appointments_bp, url_prefix="/appointments")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    @app.context_processor
    def inject_current_user():
        """Make current_user available across all Jinja2 templates."""
        user_id = session.get("user_id")
        if not user_id:
            return {"current_user": None}
        try:
            user = get_db().users.find_one({"_id": ObjectId(user_id)}, {"password_hash": 0})
            return {"current_user": user}
        except (InvalidId, PyMongoError):
            return {"current_user": None}

    app.jinja_env.globals["doctor_photo_url"] = doctor_photo_url

    return app
