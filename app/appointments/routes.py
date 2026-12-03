"""Patient appointment booking, management, and printable receipts."""

from datetime import date, datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from flask import flash, redirect, render_template, request, session, url_for
from pymongo.errors import PyMongoError

from app.appointments import appointments_bp
from app.auth.decorators import role_required
from app.db import get_db


def _patient_id():
    return ObjectId(session["user_id"])


def _appointment_for_patient(appointment_id):
    return get_db().appointments.find_one({"_id": ObjectId(appointment_id), "patient_id": _patient_id()})


def _available_slots(doctor, selected_date, exclude_id=None):
    day = selected_date.strftime("%a")
    if day not in doctor.get("available_days", []):
        return []
    query = {
        "doctor_id": {"$in": [doctor["_id"], str(doctor["_id"])]},
        "appointment_date": selected_date.isoformat(),
        "status": {"$in": ["pending", "confirmed"]},
    }
    if exclude_id:
        query["_id"] = {"$ne": exclude_id}
    taken = {
        item.get("time_slot")
        for item in get_db().appointments.find(query, {"time_slot": 1, "_id": 0})
    }
    return [slot for slot in doctor.get("slots", []) if slot not in taken]


@appointments_bp.route("/")
@role_required("patient")
def patient_dashboard():
    try:
        appointments = list(
            get_db().appointments.find({"patient_id": _patient_id()}).sort("appointment_date", 1)
        )
    except PyMongoError:
        appointments = []
        flash("Unable to load appointments. Please try again shortly.", "danger")

    today = date.today().isoformat()
    upcoming = [a for a in appointments if a.get("appointment_date", "") >= today and a.get("status") not in ("cancelled", "completed")]
    past = [a for a in appointments if a not in upcoming]
    return render_template("appointments/dashboard.html", upcoming=upcoming, past=past)


@appointments_bp.route("/book", methods=["GET", "POST"])
@appointments_bp.route("/book/<doctor_id>", methods=["GET", "POST"])
@role_required("patient")
def book_appointment(doctor_id=None):
    try:
        db = get_db()
        doctors = list(db.doctors.find({"is_active": True}).sort("name", 1))
    except PyMongoError:
        flash("Unable to load doctors right now. Please try again shortly.", "danger")
        return redirect(url_for("appointments.patient_dashboard"))

    selected_doctor = None
    if doctor_id:
        try:
            selected_doctor = db.doctors.find_one({"_id": ObjectId(doctor_id), "is_active": True})
        except (InvalidId, PyMongoError):
            selected_doctor = None
        if not selected_doctor:
            flash("Please choose an active doctor.", "warning")
            return redirect(url_for("appointments.book_appointment"))

    form = (
        request.form
        if request.method == "POST"
        else {
            "appointment_date": request.args.get("date", "").strip(),
            "time_slot": request.args.get("slot", "").strip(),
        }
    )
    if request.method == "POST":
        try:
            submitted_doctor_id = request.form.get("doctor_id", "").strip() or doctor_id or ""
            selected_doctor = db.doctors.find_one({"_id": ObjectId(submitted_doctor_id), "is_active": True})
            selected_date = date.fromisoformat(request.form.get("appointment_date", ""))
            time_slot = request.form.get("time_slot", "").strip()
            reason = request.form.get("reason", "").strip() or "General consultation"
            if not selected_doctor:
                raise ValueError("Choose a doctor.")
            if selected_date < date.today():
                raise ValueError("Choose today or a future date.")
            if not reason or len(reason) > 500:
                raise ValueError("Enter a reason for your visit (up to 500 characters).")
            if time_slot not in _available_slots(selected_doctor, selected_date):
                raise ValueError("That date or time is no longer available. Please choose another slot.")

            patient = db.users.find_one({"_id": _patient_id()}, {"full_name": 1}) or {}
            db.appointments.insert_one({
                "patient_id": _patient_id(),
                "patient_name": patient.get("full_name", "Patient"),
                "doctor_id": selected_doctor["_id"],
                "doctor_name": selected_doctor["name"],
                "department": selected_doctor["department"],
                "appointment_date": selected_date.isoformat(),
                "time_slot": time_slot,
                "reason": reason,
                "status": "pending",
                "doctor_notes": "",
                "created_at": datetime.now(timezone.utc),
            })
            flash("Appointment booked successfully.", "success")
            return redirect(url_for("appointments.patient_dashboard"))
        except (InvalidId, ValueError) as exc:
            flash(str(exc) or "Please check the booking details.", "danger")
        except PyMongoError:
            flash("Unable to book this appointment. Please try again.", "danger")

    return render_template("appointments/booking.html", doctors=doctors, doctor=selected_doctor, form=form)


@appointments_bp.route("/<appointment_id>/cancel", methods=["POST"])
@role_required("patient")
def cancel_appointment(appointment_id):
    try:
        appointment = _appointment_for_patient(appointment_id)
        if not appointment:
            flash("Appointment not found.", "warning")
        elif appointment.get("status") not in ("pending", "confirmed"):
            flash("Only pending or confirmed appointments can be cancelled.", "warning")
        else:
            get_db().appointments.update_one(
                {"_id": appointment["_id"], "patient_id": _patient_id(), "status": {"$in": ["pending", "confirmed"]}},
                {"$set": {"status": "cancelled", "updated_at": datetime.now(timezone.utc)}},
            )
            flash("Appointment cancelled.", "success")
    except (InvalidId, PyMongoError):
        flash("Unable to cancel this appointment.", "danger")
    return redirect(url_for("appointments.patient_dashboard"))


@appointments_bp.route("/<appointment_id>/reschedule", methods=["GET", "POST"])
@role_required("patient")
def reschedule_appointment(appointment_id):
    try:
        appointment = _appointment_for_patient(appointment_id)
        if not appointment:
            flash("Appointment not found.", "warning")
            return redirect(url_for("appointments.patient_dashboard"))
        if appointment.get("status") not in ("pending", "confirmed"):
            flash("Only pending or confirmed appointments can be rescheduled.", "warning")
            return redirect(url_for("appointments.patient_dashboard"))
        doctor = get_db().doctors.find_one({"_id": appointment["doctor_id"], "is_active": True})
        if not doctor:
            flash("This doctor is no longer available for booking.", "warning")
            return redirect(url_for("appointments.patient_dashboard"))

        form = request.form if request.method == "POST" else {
            "appointment_date": appointment.get("appointment_date", ""),
            "time_slot": appointment.get("time_slot", ""),
        }
        if request.method == "POST":
            selected_date = date.fromisoformat(request.form.get("appointment_date", ""))
            slot = request.form.get("time_slot", "").strip()
            if selected_date < date.today() or slot not in _available_slots(doctor, selected_date, appointment["_id"]):
                raise ValueError("That date or slot is unavailable. Please choose another.")
            get_db().appointments.update_one(
                {"_id": appointment["_id"], "patient_id": _patient_id(), "status": {"$in": ["pending", "confirmed"]}},
                {"$set": {"appointment_date": selected_date.isoformat(), "time_slot": slot, "updated_at": datetime.now(timezone.utc)}},
            )
            flash("Appointment rescheduled.", "success")
            return redirect(url_for("appointments.patient_dashboard"))
        return render_template("appointments/booking.html", doctors=[doctor], doctor=doctor, form=form, appointment=appointment)
    except (InvalidId, ValueError) as exc:
        flash(str(exc) or "Please check the new date and slot.", "danger")
        return redirect(url_for("appointments.patient_dashboard"))
    except PyMongoError:
        flash("Unable to reschedule this appointment.", "danger")
        return redirect(url_for("appointments.patient_dashboard"))


@appointments_bp.route("/<appointment_id>/slip")
@role_required("patient")
def appointment_slip(appointment_id):
    try:
        appointment = _appointment_for_patient(appointment_id)
    except (InvalidId, PyMongoError):
        appointment = None
    if not appointment:
        flash("Appointment not found.", "warning")
        return redirect(url_for("appointments.patient_dashboard"))
    return render_template("appointments/slip.html", appointment=appointment)
