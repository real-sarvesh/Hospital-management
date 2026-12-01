from datetime import datetime, timezone
from bson import ObjectId
from flask import flash, redirect, render_template, request, session, url_for
from pymongo.errors import DuplicateKeyError, PyMongoError
from werkzeug.security import check_password_hash, generate_password_hash

from app.auth import auth_bp
from app.auth.decorators import login_required
from app.db import get_db


def _safe_next_url(next_url: str | None) -> str | None:
    """Allow only relative redirect paths inside this app."""
    if next_url and next_url.startswith("/") and not next_url.startswith("//"):
        return next_url
    return None


def _role_home_url(role: str) -> str:
    """Return the default landing route for a logged-in user's role."""
    if role in ("doctor", "admin"):
        return url_for("admin.dashboard")
    return url_for("appointments.patient_dashboard")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new patient account."""
    if session.get("user_id"):
        return redirect(_role_home_url(session.get("role", "patient")))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        gender = request.form.get("gender", "").strip()
        age_raw = request.form.get("age", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not full_name or not email or not phone or not password:
            flash("Please fill in all required fields.", "danger")
            return render_template("auth/register.html", form=request.form)

        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "danger")
            return render_template("auth/register.html", form=request.form)

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("auth/register.html", form=request.form)

        age = None
        if age_raw:
            try:
                age = int(age_raw)
                if age < 0 or age > 120:
                    raise ValueError
            except ValueError:
                flash("Please enter a valid age between 0 and 120.", "danger")
                return render_template("auth/register.html", form=request.form)

        user_doc = {
            "full_name": full_name,
            "email": email,
            "phone": phone,
            "gender": gender or "Prefer not to say",
            "age": age,
            "password_hash": generate_password_hash(password),
            "role": "patient",
            "created_at": datetime.now(timezone.utc),
        }

        try:
            db = get_db()
            result = db.users.insert_one(user_doc)
            session["user_id"] = str(result.inserted_id)
            session["role"] = "patient"
            flash(f"Welcome to MediCare Hospital, {full_name}!", "success")
            return redirect(url_for("appointments.patient_dashboard"))
        except DuplicateKeyError:
            flash("An account with this email already exists. Please log in.", "warning")
            return render_template("auth/register.html", form=request.form)
        except PyMongoError:
            flash("Cannot connect to local MongoDB. Start MongoDB first and try again.", "danger")
            return render_template("auth/register.html", form=request.form)

    return render_template("auth/register.html", form={})


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate a patient, doctor, or admin user."""
    if session.get("user_id"):
        return redirect(_role_home_url(session.get("role", "patient")))

    next_url = _safe_next_url(request.args.get("next") or request.form.get("next"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Email and password are required.", "danger")
            return render_template("auth/login.html", email=email, next_url=next_url)

        try:
            user = get_db().users.find_one({"email": email})
        except PyMongoError:
            flash("Cannot connect to local MongoDB. Start MongoDB first and try again.", "danger")
            return render_template("auth/login.html", email=email, next_url=next_url)

        if not user or not check_password_hash(user["password_hash"], password):
            flash("Invalid email or password.", "danger")
            return render_template("auth/login.html", email=email, next_url=next_url)

        session["user_id"] = str(user["_id"])
        session["role"] = user.get("role", "patient")
        flash(f"Signed in as {user['full_name']}.", "success")
        return redirect(next_url or _role_home_url(session["role"]))

    return render_template("auth/login.html", email="", next_url=next_url)


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """Clear the user's session."""
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.index"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    """View and update the signed-in user's profile and password."""
    user_oid = ObjectId(session["user_id"])

    try:
        db = get_db()
        user = db.users.find_one({"_id": user_oid})
    except PyMongoError:
        flash("Cannot connect to local MongoDB.", "danger")
        return redirect(url_for("main.index"))

    if not user:
        session.clear()
        flash("Session expired. Please log in again.", "warning")
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        action = request.form.get("action", "update_profile")

        if action == "update_profile":
            full_name = request.form.get("full_name", "").strip()
            phone = request.form.get("phone", "").strip()
            gender = request.form.get("gender", "").strip()
            age_raw = request.form.get("age", "").strip()

            if not full_name or not phone:
                flash("Full name and phone number are required.", "danger")
                return render_template("auth/profile.html", user=user)

            age = None
            if age_raw:
                try:
                    age = int(age_raw)
                    if age < 0 or age > 120:
                        raise ValueError
                except ValueError:
                    flash("Please enter a valid age between 0 and 120.", "danger")
                    return render_template("auth/profile.html", user=user)

            db.users.update_one(
                {"_id": user_oid},
                {"$set": {"full_name": full_name, "phone": phone, "gender": gender, "age": age}},
            )
            flash("Profile updated successfully.", "success")
            return redirect(url_for("auth.profile"))

        if action == "change_password":
            current_pw = request.form.get("current_password", "")
            new_pw = request.form.get("new_password", "")
            confirm_pw = request.form.get("confirm_password", "")

            if not check_password_hash(user["password_hash"], current_pw):
                flash("Current password is incorrect.", "danger")
                return render_template("auth/profile.html", user=user)

            if len(new_pw) < 6 or new_pw != confirm_pw:
                flash("New passwords must match and be at least 6 characters.", "danger")
                return render_template("auth/profile.html", user=user)

            db.users.update_one(
                {"_id": user_oid},
                {"$set": {"password_hash": generate_password_hash(new_pw)}},
            )
            flash("Password updated successfully.", "success")
            return redirect(url_for("auth.profile"))

    return render_template("auth/profile.html", user=user)
