"""Seed local MongoDB with sample departments, users, and doctors."""

from datetime import datetime, timezone
from werkzeug.security import generate_password_hash

from app import create_app
from app.db import check_db_connection, ensure_indexes, get_db

DEPARTMENTS = [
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

DOCTORS_DATA = [
    {
        "email": "aarav.mehta@medicare.local",
        "name": "Dr. Aarav Mehta",
        "phone": "9811100001",
        "department": "Cardiology",
        "specialization": "Interventional Cardiologist",
        "qualification": "MD, DM (Cardiology)",
        "experience_years": 12,
        "consultation_fee": 700,
        "room_number": "204-B",
        "bio": "Specializes in preventive cardiology, hypertension, and non-invasive heart diagnostics.",
        "available_days": ["Mon", "Tue", "Wed", "Thu", "Fri"],
        "slots": ["09:30", "10:00", "10:30", "11:00", "16:00", "16:30"],
    },
    {
        "email": "priya.nair@medicare.local",
        "name": "Dr. Priya Nair",
        "phone": "9811100002",
        "department": "Pediatrics",
        "specialization": "Pediatrician & Neonatologist",
        "qualification": "MBBS, MD (Pediatrics)",
        "experience_years": 9,
        "consultation_fee": 500,
        "room_number": "108-A",
        "bio": "Dedicated to child wellness, immunizations, and adolescent health care.",
        "available_days": ["Mon", "Wed", "Thu", "Fri", "Sat"],
        "slots": ["10:00", "10:30", "11:00", "11:30", "17:00", "17:30"],
    },
    {
        "email": "rohan.kulkarni@medicare.local",
        "name": "Dr. Rohan Kulkarni",
        "phone": "9811100003",
        "department": "Orthopedics",
        "specialization": "Joint & Sports Injury Specialist",
        "qualification": "MS (Orthopedics)",
        "experience_years": 11,
        "consultation_fee": 650,
        "room_number": "302-C",
        "bio": "Focuses on fracture management, sports injuries, and arthroscopic care.",
        "available_days": ["Tue", "Wed", "Thu", "Sat"],
        "slots": ["09:00", "09:30", "10:00", "15:00", "15:30", "16:00"],
    },
    {
        "email": "neha.kapoor@medicare.local",
        "name": "Dr. Neha Kapoor",
        "phone": "9811100004",
        "department": "Dermatology",
        "specialization": "Clinical Dermatologist",
        "qualification": "MD (Dermatology)",
        "experience_years": 7,
        "consultation_fee": 550,
        "room_number": "115-A",
        "bio": "Treats eczema, acne, skin allergies, and hair scalp disorders.",
        "available_days": ["Mon", "Tue", "Thu", "Fri"],
        "slots": ["11:00", "11:30", "12:00", "16:30", "17:00"],
    },
]


def seed() -> None:
    app = create_app()
    with app.app_context():
        ok, message = check_db_connection()
        if not ok:
            print(f"[ERROR] {message}")
            print("Please start your local MongoDB service and run `python seed.py` again.")
            return

        ensure_indexes()
        db = get_db()
        now = datetime.now(timezone.utc)

        for dept in DEPARTMENTS:
            db.departments.update_one({"slug": dept["slug"]}, {"$set": dept}, upsert=True)

        # Seed demo patient
        db.users.update_one(
            {"email": "patient@medicare.local"},
            {
                "$setOnInsert": {
                    "full_name": "Ananya Sharma",
                    "email": "patient@medicare.local",
                    "phone": "9876543210",
                    "gender": "Female",
                    "age": 28,
                    "password_hash": generate_password_hash("Patient@123"),
                    "role": "patient",
                    "created_at": now,
                }
            },
            upsert=True,
        )

        # Seed demo admin
        db.users.update_one(
            {"email": "admin@medicare.local"},
            {
                "$setOnInsert": {
                    "full_name": "Hospital Admin",
                    "email": "admin@medicare.local",
                    "phone": "9800000000",
                    "gender": "Prefer not to say",
                    "age": None,
                    "password_hash": generate_password_hash("Admin@123"),
                    "role": "admin",
                    "created_at": now,
                }
            },
            upsert=True,
        )

        # Seed demo doctors + matching doctor user accounts
        for doc in DOCTORS_DATA:
            db.users.update_one(
                {"email": doc["email"]},
                {
                    "$setOnInsert": {
                        "full_name": doc["name"],
                        "email": doc["email"],
                        "phone": doc["phone"],
                        "gender": "Prefer not to say",
                        "age": None,
                        "password_hash": generate_password_hash("Doctor@123"),
                        "role": "doctor",
                        "created_at": now,
                    }
                },
                upsert=True,
            )
            user = db.users.find_one({"email": doc["email"]})
            doctor_payload = {
                "user_id": user["_id"],
                "name": doc["name"],
                "department": doc["department"],
                "specialization": doc["specialization"],
                "qualification": doc["qualification"],
                "experience_years": doc["experience_years"],
                "consultation_fee": doc["consultation_fee"],
                "room_number": doc["room_number"],
                "bio": doc["bio"],
                "available_days": doc["available_days"],
                "slots": doc["slots"],
                "is_active": True,
            }
            db.doctors.update_one({"user_id": user["_id"]}, {"$set": doctor_payload}, upsert=True)

        print("Seeded local MongoDB successfully!")
        print("Demo logins:")
        print("  Patient -> patient@medicare.local / Patient@123")
        print("  Doctor  -> aarav.mehta@medicare.local / Doctor@123")
        print("  Admin   -> admin@medicare.local / Admin@123")


if __name__ == "__main__":
    seed()
