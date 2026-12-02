
from datetime import datetime

from bson import ObjectId
from bson.errors import InvalidId
from flask import render_template, request, jsonify, abort, session
from pymongo.errors import PyMongoError

from app.db import check_db_connection, get_db
from app.doctors import doctors_bp


# --------------------------------------------------
# 1. DOCTOR DIRECTORY
# --------------------------------------------------

@doctors_bp.route("/")
def list_doctors():

    search = request.args.get("search", "").strip()
    department = request.args.get("department", "").strip()
    max_fee = request.args.get("max_fee", "").strip()
    available_day = request.args.get("available_day", "").strip()
    min_experience = request.args.get("min_experience", "").strip()

    doctors = []
    departments = []

    db_ok, _ = check_db_connection()

    if db_ok:
        try:
            db = get_db()

            query = {"is_active": True}

            if search:
                query["name"] = {
                    "$regex": search,
                    "$options": "i"
                }

            if department:
                query["department"] = {
                    "$regex": f"^{department}$",
                    "$options": "i"
                }

            if max_fee:
                try:
                    fee = float(max_fee)
                    if fee >= 0:
                        query["consultation_fee"] = {"$lte": fee}
                except ValueError:
                    pass

            if available_day:
                query["available_days"] = available_day

            if min_experience:
                try:
                    experience = int(min_experience)
                    if experience >= 0:
                        query["experience_years"] = {"$gte": experience}
                except ValueError:
                    pass

            doctors = list(
                db.doctors.find(query).sort("name", 1)
            )

            departments = list(
                db.departments.find().sort("name", 1)
            )

        except PyMongoError:
            doctors = []
            departments = []

    return render_template(
        "doctors/list.html",
        doctors=doctors,
        departments=departments,
        selected_department=department,
        search=search,
        max_fee=max_fee,
        available_day=available_day,
        min_experience=min_experience,
        db_ok=db_ok
    )


# --------------------------------------------------
# 2. DOCTOR DETAILS
# --------------------------------------------------

@doctors_bp.route("/<doctor_id>")
def doctor_detail(doctor_id):

    db_ok, _ = check_db_connection()

    if not db_ok:
        abort(503)

    try:
        doctor = get_db().doctors.find_one({
            "_id": ObjectId(doctor_id),
            "is_active": True
        })

        if not doctor:
            abort(404)

        return render_template(
            "doctors/detail.html",
            doctor=doctor,
            db_ok=db_ok
        )

    except InvalidId:
        abort(404)

    except PyMongoError:
        abort(503)


# --------------------------------------------------
# 3. DOCTOR AVAILABILITY
# --------------------------------------------------

@doctors_bp.route("/<doctor_id>/availability")
def doctor_availability(doctor_id):

    selected_date = request.args.get("date", "").strip()

    try:
        object_id = ObjectId(doctor_id)
    except InvalidId:
        return jsonify({"error": "Invalid doctor ID"}), 400

    try:
        date_obj = datetime.strptime(
            selected_date, "%Y-%m-%d"
        ).date()
    except ValueError:
        return jsonify({"error": "Invalid date"}), 400

    db_ok, _ = check_db_connection()

    if not db_ok:
        return jsonify({"error": "Database unavailable"}), 503

    try:
        db = get_db()

        doctor = db.doctors.find_one({
            "_id": object_id,
            "is_active": True
        })

        if not doctor:
            return jsonify({"error": "Doctor not found"}), 404

        day_name = date_obj.strftime("%a")

        if day_name not in doctor.get("available_days", []):
            return jsonify({
                "date": selected_date,
                "available_slots": [],
                "message": "Doctor is unavailable on this day"
            })

        all_slots = doctor.get("slots", [])

        booked_appointments = list(
            db.appointments.find({
                "doctor_id": {"$in": [object_id, doctor_id]},
                "appointment_date": selected_date,
                "time_slot": {"$in": all_slots},
                "status": {"$in": ["pending", "confirmed"]}
            }, {"time_slot": 1, "_id": 0})
        )

        booked_slots = {
            item["time_slot"]
            for item in booked_appointments
            if item.get("time_slot")
        }

        available_slots = [
            slot for slot in all_slots
            if slot not in booked_slots
        ]

        return jsonify({
            "doctor_id": doctor_id,
            "date": selected_date,
            "available_slots": available_slots,
            "booked_slots": sorted(booked_slots)
        })

    except PyMongoError:
        return jsonify({"error": "Unable to fetch availability"}), 500


# --------------------------------------------------
# 4. BOOK APPOINTMENT
# --------------------------------------------------

@doctors_bp.route("/<doctor_id>/book", methods=["POST"])
def book_appointment(doctor_id):

    try:
        object_id = ObjectId(doctor_id)
    except InvalidId:
        return jsonify({"error": "Invalid doctor ID"}), 400

    data = request.get_json(silent=True) or {}

    appointment_date = data.get("date")
    time_slot = data.get("time_slot")

    if not appointment_date or not time_slot:
        return jsonify({
            "error": "Date and time slot are required"
        }), 400

    try:
        date_obj = datetime.strptime(
            appointment_date, "%Y-%m-%d"
        ).date()
    except ValueError:
        return jsonify({"error": "Invalid appointment date"}), 400

    # Replace patient_id with the actual session key
    # used by your login system.
    patient_id = session.get("patient_id")

    if not patient_id:
        return jsonify({
            "error": "Please log in as a patient before booking"
        }), 401

    db_ok, _ = check_db_connection()

    if not db_ok:
        return jsonify({"error": "Database unavailable"}), 503

    try:
        db = get_db()

        doctor = db.doctors.find_one({
            "_id": object_id,
            "is_active": True
        })

        if not doctor:
            return jsonify({"error": "Doctor not found"}), 404

        if time_slot not in doctor.get("slots", []):
            return jsonify({"error": "Invalid time slot"}), 400

        if date_obj.strftime("%a") not in doctor.get("available_days", []):
            return jsonify({"error": "Doctor unavailable on this day"}), 400

        # Atomically reserve the slot.
        # Requires a unique index on doctor_id,
        # appointment_date and time_slot for active bookings.
        appointment = {
            "doctor_id": object_id,
            "patient_id": ObjectId(patient_id),
            "appointment_date": appointment_date,
            "time_slot": time_slot,
            "status": "pending",
            "created_at": datetime.utcnow()
        }

        try:
            db.appointments.insert_one(appointment)

        except PyMongoError:
            return jsonify({
                "error": "Unable to book appointment. Please check whether the slot is already booked."
            }), 409

        return jsonify({
            "message": "Appointment booked successfully!",
            "status": "pending"
        }), 201

    except InvalidId:
        return jsonify({"error": "Invalid patient ID"}), 400

    except PyMongoError:
        return jsonify({"error": "Booking failed"}), 500


# --------------------------------------------------
# 5. DEPARTMENTS
# --------------------------------------------------

@doctors_bp.route("/departments")
def list_departments():

    db_ok, _ = check_db_connection()

    departments = []

    if db_ok:
        try:
            departments = list(
                get_db().departments.find().sort("name", 1)
            )
        except PyMongoError:
            departments = []

    return render_template(
        "doctors/departments.html",
        departments=departments,
        db_ok=db_ok
    )
