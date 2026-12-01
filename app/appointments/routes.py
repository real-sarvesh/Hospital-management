"""
Person 3 Module — Appointment Booking & Patient Dashboard
TODOs for Person 3:
- Add POST /appointments/book/<doctor_id> with double-booking prevention.
- Add cancel / reschedule endpoints and printable appointment slip.
"""

from bson import ObjectId
from flask import render_template, session
from pymongo.errors import PyMongoError

from app.appointments import appointments_bp
from app.auth.decorators import login_required
from app.db import get_db


@appointments_bp.route("/")
@login_required
def patient_dashboard():
    """Starter patient dashboard showing the logged-in user's appointments."""
    appointments = []
    try:
        appointments = list(
            get_db().appointments.find({"patient_id": ObjectId(session["user_id"])}).sort("created_at", -1)
        )
    except PyMongoError:
        appointments = []

    return render_template("appointments/dashboard.html", appointments=appointments)
