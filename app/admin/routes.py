"""Person 4 Module — Doctor Portal & Admin Panel."""

import re
from datetime import date, datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from flask import flash, redirect, render_template, request, session, url_for
from pymongo.errors import DuplicateKeyError, PyMongoError
from werkzeug.security import generate_password_hash

from app.admin import admin_bp
from app.auth.decorators import role_required
from app.db import get_db

VALID_DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
VALID_STATUSES = ["pending", "confirmed", "completed", "cancelled"]
TIME_SLOT_RE = re.compile(r"^\d{2}:\d{2}$")


def _parse_slots(raw_slots: str) -> list[str]:
    """Parse comma-separated HH:MM time slots, preserving order without duplicates."""
    seen = set()
    parsed = []
    for item in raw_slots.split(","):
        slot = item.strip()
        if TIME_SLOT_RE.match(slot) and slot not in seen:
            seen.add(slot)
            parsed.append(slot)
    return parsed


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    return slug or "department"


def _current_doctor(db):
    return db.doctors.find_one({"user_id": ObjectId(session["user_id"])})


@admin_bp.route("/")
@role_required("doctor", "admin")
def dashboard():
    """Render Doctor Portal for doctors or Hospital Admin Panel for admins."""
    role = session.get("role")
    try:
        db = get_db()
    except PyMongoError:
        flash("Database unavailable. Please ensure local MongoDB is running.", "danger")
        return redirect(url_for("main.index"))

    if role == "doctor":
        doctor = _current_doctor(db)
        if not doctor:
            flash("Doctor profile not found for this account. Contact an administrator.", "warning")
            return render_template(
                "admin/doctor_portal.html",
                doctor=None,
                appointments=[],
                stats={"total": 0, "pending": 0, "confirmed": 0, "completed": 0},
                status_filter="",
                date_filter="",
                valid_days=VALID_DAYS,
                valid_statuses=VALID_STATUSES,
            )

        status_filter = request.args.get("status", "").strip()
        date_filter = request.args.get("date", "").strip()
        query = {"doctor_id": {"$in": [doctor["_id"], str(doctor["_id"])]}}
        if status_filter in VALID_STATUSES:
            query["status"] = status_filter
        if date_filter:
            query["appointment_date"] = date_filter

        appointments = list(
            db.appointments.find(query).sort([("appointment_date", 1), ("time_slot", 1)])
        )
        all_mine = list(
            db.appointments.find({"doctor_id": {"$in": [doctor["_id"], str(doctor["_id"])]}}, {"status": 1, "appointment_date": 1})
        )
        today_str = date.today().isoformat()
        stats = {
            "total": len(all_mine),
            "today": sum(1 for a in all_mine if a.get("appointment_date") == today_str and a.get("status") != "cancelled"),
            "pending": sum(1 for a in all_mine if a.get("status") == "pending"),
            "confirmed": sum(1 for a in all_mine if a.get("status") == "confirmed"),
            "completed": sum(1 for a in all_mine if a.get("status") == "completed"),
        }
        return render_template(
            "admin/doctor_portal.html",
            doctor=doctor,
            appointments=appointments,
            stats=stats,
            status_filter=status_filter,
            date_filter=date_filter,
            valid_days=VALID_DAYS,
            valid_statuses=VALID_STATUSES,
        )

    # Admin view
    status_filter = request.args.get("status", "").strip()
    dept_filter = request.args.get("department", "").strip()

    appt_query = {}
    if status_filter in VALID_STATUSES:
        appt_query["status"] = status_filter
    if dept_filter:
        appt_query["department"] = dept_filter

    doctors = list(db.doctors.find().sort("name", 1))
    departments = list(db.departments.find().sort("name", 1))
    appointments = list(db.appointments.find(appt_query).sort("created_at", -1).limit(50))

    today_str = date.today().isoformat()
    stats = {
        "total_doctors": len(doctors),
        "active_doctors": sum(1 for d in doctors if d.get("is_active", True)),
        "departments": len(departments),
        "patients": db.users.count_documents({"role": "patient"}),
        "today_appointments": db.appointments.count_documents(
            {"appointment_date": today_str, "status": {"$ne": "cancelled"}}
        ),
        "pending_appointments": db.appointments.count_documents({"status": "pending"}),
        "total_appointments": db.appointments.count_documents({}),
    }
    return render_template(
        "admin/dashboard.html",
        stats=stats,
        doctors=doctors,
        departments=departments,
        appointments=appointments,
        status_filter=status_filter,
        dept_filter=dept_filter,
        valid_days=VALID_DAYS,
        valid_statuses=VALID_STATUSES,
    )


# --------------------------------------------------
# DOCTOR PORTAL ACTIONS
# --------------------------------------------------


@admin_bp.route("/doctor/appointments/<appointment_id>/update", methods=["POST"])
@role_required("doctor")
def doctor_update_appointment(appointment_id):
    """Update status and doctor visit notes for one of the doctor's appointments."""
    new_status = request.form.get("status", "").strip()
    doctor_notes = request.form.get("doctor_notes", "").strip()

    if new_status not in VALID_STATUSES:
        flash("Invalid appointment status.", "danger")
        return redirect(url_for("admin.dashboard"))
    if len(doctor_notes) > 1000:
        flash("Doctor notes must be 1000 characters or fewer.", "danger")
        return redirect(url_for("admin.dashboard"))

    try:
        db = get_db()
        doctor = _current_doctor(db)
        if not doctor:
            flash("Doctor profile not found.", "danger")
            return redirect(url_for("admin.dashboard"))

        result = db.appointments.update_one(
            {
                "_id": ObjectId(appointment_id),
                "doctor_id": {"$in": [doctor["_id"], str(doctor["_id"])]},
            },
            {
                "$set": {
                    "status": new_status,
                    "doctor_notes": doctor_notes,
                    "updated_at": datetime.now(timezone.utc),
                }
            },
        )
        if result.matched_count == 0:
            flash("Appointment not found for your account.", "warning")
        else:
            flash("Appointment updated successfully.", "success")
    except (InvalidId, PyMongoError):
        flash("Unable to update appointment.", "danger")

    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/doctor/availability", methods=["POST"])
@role_required("doctor")
def doctor_update_availability():
    """Update the logged-in doctor's available days, time slots, fee, and room."""
    days = [d for d in request.form.getlist("available_days") if d in VALID_DAYS]
    slots = _parse_slots(request.form.get("slots", ""))
    room_number = request.form.get("room_number", "").strip()
    fee_raw = request.form.get("consultation_fee", "").strip()

    if not days:
        flash("Select at least one available day.", "danger")
        return redirect(url_for("admin.dashboard"))
    if not slots:
        flash("Enter at least one valid time slot in HH:MM format (e.g. 09:30, 10:00).", "danger")
        return redirect(url_for("admin.dashboard"))

    try:
        fee = int(float(fee_raw))
        if fee < 0:
            raise ValueError
    except ValueError:
        flash("Consultation fee must be a non-negative number.", "danger")
        return redirect(url_for("admin.dashboard"))

    try:
        db = get_db()
        doctor = _current_doctor(db)
        if not doctor:
            flash("Doctor profile not found.", "danger")
            return redirect(url_for("admin.dashboard"))

        db.doctors.update_one(
            {"_id": doctor["_id"]},
            {
                "$set": {
                    "available_days": days,
                    "slots": slots,
                    "consultation_fee": fee,
                    "room_number": room_number or doctor.get("room_number", ""),
                }
            },
        )
        flash("Schedule and consultation details updated.", "success")
    except PyMongoError:
        flash("Unable to update schedule.", "danger")

    return redirect(url_for("admin.dashboard"))


# --------------------------------------------------
# ADMIN PANEL ACTIONS
# --------------------------------------------------


@admin_bp.route("/doctors/add", methods=["POST"])
@role_required("admin")
def admin_add_doctor():
    """Create a doctor login user and matching doctor directory profile."""
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    phone = request.form.get("phone", "").strip()
    password = request.form.get("password", "").strip() or "Doctor@123"
    department = request.form.get("department", "").strip()
    specialization = request.form.get("specialization", "").strip()
    qualification = request.form.get("qualification", "").strip()
    room_number = request.form.get("room_number", "").strip()
    bio = request.form.get("bio", "").strip()
    days = [d for d in request.form.getlist("available_days") if d in VALID_DAYS]
    slots = _parse_slots(request.form.get("slots", ""))

    if not name or not email or not phone or not department or not specialization:
        flash("Name, email, phone, department, and specialization are required.", "danger")
        return redirect(url_for("admin.dashboard"))

    if len(password) < 6:
        flash("Doctor password must be at least 6 characters.", "danger")
        return redirect(url_for("admin.dashboard"))

    if not days:
        days = ["Mon", "Tue", "Wed", "Thu", "Fri"]
    if not slots:
        slots = ["09:30", "10:00", "10:30", "11:00"]

    try:
        experience = max(0, int(request.form.get("experience_years", "1") or 1))
        fee = max(0, int(float(request.form.get("consultation_fee", "500") or 500)))
    except ValueError:
        flash("Experience and consultation fee must be valid numbers.", "danger")
        return redirect(url_for("admin.dashboard"))

    try:
        db = get_db()
        user_res = db.users.insert_one(
            {
                "full_name": name,
                "email": email,
                "phone": phone,
                "gender": "Prefer not to say",
                "age": None,
                "password_hash": generate_password_hash(password),
                "role": "doctor",
                "created_at": datetime.now(timezone.utc),
            }
        )
        db.doctors.insert_one(
            {
                "user_id": user_res.inserted_id,
                "name": name,
                "department": department,
                "specialization": specialization,
                "qualification": qualification or "MBBS, MD",
                "experience_years": experience,
                "consultation_fee": fee,
                "room_number": room_number or "101-A",
                "bio": bio,
                "available_days": days,
                "slots": slots,
                "is_active": True,
            }
        )
        flash(f"Added {name} to {department}.", "success")
    except DuplicateKeyError:
        flash("A user account with this email already exists.", "warning")
    except PyMongoError:
        flash("Unable to add doctor right now.", "danger")

    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/doctors/<doctor_id>/edit", methods=["GET", "POST"])
@role_required("admin")
def admin_edit_doctor(doctor_id):
    """View and update an existing doctor's profile and schedule."""
    try:
        db = get_db()
        doctor = db.doctors.find_one({"_id": ObjectId(doctor_id)})
        departments = list(db.departments.find().sort("name", 1))
    except (InvalidId, PyMongoError):
        doctor = None
        departments = []

    if not doctor:
        flash("Doctor not found.", "warning")
        return redirect(url_for("admin.dashboard"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        department = request.form.get("department", "").strip()
        specialization = request.form.get("specialization", "").strip()
        qualification = request.form.get("qualification", "").strip()
        room_number = request.form.get("room_number", "").strip()
        bio = request.form.get("bio", "").strip()
        days = [d for d in request.form.getlist("available_days") if d in VALID_DAYS]
        slots = _parse_slots(request.form.get("slots", ""))

        if not name or not department or not specialization or not days or not slots:
            flash("Name, department, specialization, days, and valid HH:MM slots are required.", "danger")
            return render_template(
                "admin/edit_doctor.html",
                doctor=doctor,
                departments=departments,
                valid_days=VALID_DAYS,
            )

        try:
            experience = max(0, int(request.form.get("experience_years", "0") or 0))
            fee = max(0, int(float(request.form.get("consultation_fee", "0") or 0)))
        except ValueError:
            flash("Experience and consultation fee must be valid numbers.", "danger")
            return render_template(
                "admin/edit_doctor.html",
                doctor=doctor,
                departments=departments,
                valid_days=VALID_DAYS,
            )

        try:
            db.doctors.update_one(
                {"_id": doctor["_id"]},
                {
                    "$set": {
                        "name": name,
                        "department": department,
                        "specialization": specialization,
                        "qualification": qualification,
                        "experience_years": experience,
                        "consultation_fee": fee,
                        "room_number": room_number,
                        "bio": bio,
                        "available_days": days,
                        "slots": slots,
                    }
                },
            )
            if doctor.get("user_id"):
                db.users.update_one({"_id": doctor["user_id"]}, {"$set": {"full_name": name}})
            flash(f"Updated {name}.", "success")
            return redirect(url_for("admin.dashboard"))
        except PyMongoError:
            flash("Unable to update doctor.", "danger")

    return render_template(
        "admin/edit_doctor.html",
        doctor=doctor,
        departments=departments,
        valid_days=VALID_DAYS,
    )


@admin_bp.route("/doctors/<doctor_id>/toggle", methods=["POST"])
@role_required("admin")
def admin_toggle_doctor(doctor_id):
    """Activate or deactivate a doctor profile."""
    try:
        db = get_db()
        doctor = db.doctors.find_one({"_id": ObjectId(doctor_id)})
        if not doctor:
            flash("Doctor not found.", "warning")
        else:
            new_state = not doctor.get("is_active", True)
            db.doctors.update_one({"_id": doctor["_id"]}, {"$set": {"is_active": new_state}})
            label = "activated" if new_state else "deactivated"
            flash(f"{doctor['name']} {label}.", "success")
    except (InvalidId, PyMongoError):
        flash("Unable to change doctor status.", "danger")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/departments/add", methods=["POST"])
@role_required("admin")
def admin_add_department():
    """Add a new medical department."""
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    icon = request.form.get("icon", "").strip() or "🏥"

    if not name or not description:
        flash("Department name and description are required.", "danger")
        return redirect(url_for("admin.dashboard"))

    try:
        get_db().departments.insert_one(
            {
                "name": name,
                "slug": _slugify(name),
                "description": description,
                "icon": icon,
            }
        )
        flash(f"Department '{name}' added.", "success")
    except DuplicateKeyError:
        flash("A department with that name/slug already exists.", "warning")
    except PyMongoError:
        flash("Unable to add department.", "danger")

    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/departments/<dept_id>/delete", methods=["POST"])
@role_required("admin")
def admin_delete_department(dept_id):
    """Delete a department if no doctors are assigned to it."""
    try:
        db = get_db()
        dept = db.departments.find_one({"_id": ObjectId(dept_id)})
        if not dept:
            flash("Department not found.", "warning")
        elif db.doctors.count_documents({"department": dept["name"]}) > 0:
            flash(f"Cannot delete '{dept['name']}' while doctors are assigned to it.", "warning")
        else:
            db.departments.delete_one({"_id": dept["_id"]})
            flash(f"Department '{dept['name']}' deleted.", "success")
    except (InvalidId, PyMongoError):
        flash("Unable to delete department.", "danger")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/appointments/<appointment_id>/status", methods=["POST"])
@role_required("admin")
def admin_update_appointment_status(appointment_id):
    """Allow reception/admin to update an appointment's status."""
    new_status = request.form.get("status", "").strip()
    if new_status not in VALID_STATUSES:
        flash("Invalid status selected.", "danger")
        return redirect(url_for("admin.dashboard"))

    try:
        result = get_db().appointments.update_one(
            {"_id": ObjectId(appointment_id)},
            {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc)}},
        )
        if result.matched_count == 0:
            flash("Appointment not found.", "warning")
        else:
            flash("Appointment status updated.", "success")
    except (InvalidId, PyMongoError):
        flash("Unable to update appointment status.", "danger")
    return redirect(url_for("admin.dashboard"))
