"""
Person 4 Module — Doctor Portal & Admin Panel
TODOs for Person 4:
- Doctor view: today's queue, confirm/complete/cancel appointments, add doctor_notes.
- Admin view: CRUD for doctors and departments, overview metrics.
"""

from flask import render_template, session

from app.admin import admin_bp
from app.auth.decorators import role_required


@admin_bp.route("/")
@role_required("doctor", "admin")
def dashboard():
    """Starter portal protected by Person 1's @role_required decorator."""
    return render_template("admin/dashboard.html", role=session.get("role"))
