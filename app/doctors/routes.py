"""
Person 2 Module — Doctor Directory, Search & Availability
TODOs for Person 2:
- Add search by doctor name and filter by department/fee/day.
- Build GET /doctors/<doctor_id> profile page with real-time open slots for a selected date.
"""

from flask import render_template, request
from pymongo.errors import PyMongoError

from app.db import check_db_connection, get_db
from app.doctors import doctors_bp


@doctors_bp.route("/")
def list_doctors():
    """Starter listing page that displays active doctors from MongoDB."""
    department = request.args.get("department", "").strip()
    doctors = []
    db_ok, _ = check_db_connection()

    if db_ok:
        try:
            query = {"is_active": True}
            if department:
                query["department"] = department
            doctors = list(get_db().doctors.find(query))
        except PyMongoError:
            doctors = []

    return render_template(
        "doctors/list.html",
        doctors=doctors,
        selected_department=department,
        db_ok=db_ok,
    )
