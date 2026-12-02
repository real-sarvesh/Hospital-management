"""
Seed script for MediCare Hospital.
Creates departments, doctors (with login accounts) and demo users.
Run:  python seed.py
"""
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash

from app import create_app
from app.db import check_db_connection, ensure_indexes, get_db

# ---------------------------------------------------------------- departments
DEPARTMENTS = [
    {"name": "Cardiology", "slug": "cardiology", "icon": "❤️",
     "description": "Heart checkups, ECG, interventional cardiac care, and blood pressure management."},
    {"name": "Orthopedics", "slug": "orthopedics", "icon": "🦴",
     "description": "Bone, joint, sports injury treatment, and physiotherapy consultations."},
    {"name": "Pediatrics", "slug": "pediatrics", "icon": "🩺",
     "description": "Child health, vaccinations, growth tracking, and newborn specialist care."},
    {"name": "Dermatology", "slug": "dermatology", "icon": "✨",
     "description": "Skin, hair, allergy diagnostics, and clinical dermatology treatments."},
    {"name": "Neurology", "slug": "neurology", "icon": "🧠",
     "description": "Migraine, nerve disorders, stroke prevention, and neuro diagnostics."},
    {"name": "General Medicine", "slug": "general-medicine", "icon": "🏥",
     "description": "Primary family care, fever clinic, diabetes screening, and preventive checkups."},
    {"name": "ENT", "slug": "ent", "icon": "👂",
     "description": "Ear, nose and throat care, hearing tests, sinus and allergy treatment."},
    {"name": "Gynecology", "slug": "gynecology", "icon": "🌸",
     "description": "Women's health, pregnancy care, fertility and routine checkups."},
    {"name": "Ophthalmology", "slug": "ophthalmology", "icon": "👁️",
     "description": "Eye exams, vision correction, cataract and retina care."},
    {"name": "Dentistry", "slug": "dentistry", "icon": "🦷",
     "description": "Dental checkups, root canals, braces and oral surgery."},
]

# ------------------------------------------------------------------- doctors
MORNING = ["09:00", "09:30", "10:00", "10:30", "11:00"]
EVENING = ["16:00", "16:30", "17:00", "17:30"]
FULL = ["09:30", "10:00", "11:00", "15:00", "16:00", "17:00"]
WEEK = ["Mon", "Tue", "Wed", "Thu", "Fri"]

# (name, department, specialization, qualification, experience, fee, room, bio, days, slots)
DOCTOR_ROWS = [
    # ---- Cardiology
    ("Dr. Aarav Mehta", "Cardiology", "Interventional Cardiologist", "MD, DM (Cardiology)", 12, 700, "204-B",
     "Specializes in preventive cardiology, hypertension, and non-invasive heart diagnostics.",
     WEEK, ["09:30", "10:00", "10:30", "11:00", "16:00", "16:30"]),
    ("Dr. Sanjay Iyer", "Cardiology", "Cardiac Electrophysiologist", "MD, DM (Cardiology)", 15, 800, "205-A",
     "Expert in heart rhythm disorders and pacemaker care.", WEEK, MORNING),
    ("Dr. Meera Joshi", "Cardiology", "Preventive Cardiologist", "MD, DNB (Cardiology)", 8, 600, "206-B",
     "Cholesterol, BP and lifestyle heart care.", ["Mon", "Wed", "Fri", "Sat"], EVENING),
    ("Dr. Vikram Rao", "Cardiology", "Heart Failure Specialist", "MD, DM (Cardiology)", 10, 750, "207-A",
     "Heart failure and post-surgery recovery.", ["Tue", "Thu", "Sat"], FULL),

    # ---- Pediatrics
    ("Dr. Priya Nair", "Pediatrics", "Pediatrician & Neonatologist", "MBBS, MD (Pediatrics)", 9, 500, "108-A",
     "Dedicated to child wellness, immunizations, and adolescent health care.",
     ["Mon", "Wed", "Thu", "Fri", "Sat"], ["10:00", "10:30", "11:00", "11:30", "17:00", "17:30"]),
    ("Dr. Kavita Desai", "Pediatrics", "Child Development Specialist", "MBBS, DCH", 6, 450, "109-A",
     "Child growth, development and nutrition.", WEEK, MORNING),
    ("Dr. Arjun Bhatia", "Pediatrics", "Pediatric Pulmonologist", "MD (Pediatrics)", 10, 550, "110-B",
     "Asthma, allergies and childhood breathing problems.", ["Mon", "Tue", "Thu", "Sat"], EVENING),
    ("Dr. Sneha Pillai", "Pediatrics", "Neonatal Care Specialist", "MD, DM (Neonatology)", 12, 600, "111-A",
     "Newborn and premature baby care.", ["Wed", "Thu", "Fri"], FULL),

    # ---- Orthopedics
    ("Dr. Rohan Kulkarni", "Orthopedics", "Joint & Sports Injury Specialist", "MS (Orthopedics)", 11, 650, "302-C",
     "Focuses on fracture management, sports injuries, and arthroscopic care.",
     ["Tue", "Wed", "Thu", "Sat"], ["09:00", "09:30", "10:00", "15:00", "15:30", "16:00"]),
    ("Dr. Imran Shaikh", "Orthopedics", "Spine Specialist", "MS (Orthopedics), MCh", 14, 750, "303-A",
     "Back pain, spine disorders and posture correction.", WEEK, MORNING),
    ("Dr. Anjali Verma", "Orthopedics", "Knee & Hip Replacement Surgeon", "MS (Orthopedics)", 9, 700, "304-B",
     "Joint replacement and arthritis management.", ["Mon", "Wed", "Fri"], EVENING),
    ("Dr. Deepak Patil", "Orthopedics", "Rehab Specialist", "MPT, MBBS", 7, 500, "305-C",
     "Post-injury rehabilitation and mobility therapy.", ["Tue", "Thu", "Sat"], FULL),

    # ---- Dermatology
    ("Dr. Neha Kapoor", "Dermatology", "Clinical Dermatologist", "MD (Dermatology)", 7, 550, "115-A",
     "Treats eczema, acne, skin allergies, and hair scalp disorders.",
     ["Mon", "Tue", "Thu", "Fri"], ["11:00", "11:30", "12:00", "16:30", "17:00"]),
    ("Dr. Ritu Malhotra", "Dermatology", "Cosmetic Dermatologist", "MD (Dermatology)", 10, 650, "116-A",
     "Acne scars, pigmentation and skin rejuvenation.", WEEK, MORNING),
    ("Dr. Farhan Ali", "Dermatology", "Pediatric Dermatologist", "MD, DNB (Dermatology)", 8, 600, "117-B",
     "Skin conditions in children and teenagers.", ["Mon", "Wed", "Sat"], EVENING),
    ("Dr. Pooja Menon", "Dermatology", "Trichologist", "MD (Dermatology)", 6, 500, "118-A",
     "Hair loss, dandruff and scalp treatments.", ["Tue", "Thu", "Fri"], FULL),

    # ---- Neurology
    ("Dr. Karan Singh", "Neurology", "Neurologist", "MD, DM (Neurology)", 13, 800, "401-A",
     "Migraine, epilepsy and nerve disorders.", WEEK, MORNING),
    ("Dr. Divya Reddy", "Neurology", "Stroke Specialist", "MD, DM (Neurology)", 9, 750, "402-B",
     "Stroke prevention and rehabilitation.", ["Mon", "Wed", "Fri"], EVENING),
    ("Dr. Manish Gupta", "Neurology", "Neuro Diagnostics Specialist", "MD, DM (Neurology)", 11, 700, "403-A",
     "EEG, EMG and neuro diagnostic testing.", ["Tue", "Thu", "Sat"], FULL),
    ("Dr. Alok Trivedi", "Neurology", "Movement Disorder Specialist", "MD, DM (Neurology)", 16, 850, "404-C",
     "Parkinson's disease and movement disorders.", ["Mon", "Thu", "Fri"], MORNING),

    # ---- General Medicine
    ("Dr. Nandini Kulkarni", "General Medicine", "Family Physician", "MBBS, MD (Medicine)", 10, 400, "101-A",
     "Primary care for all ages and preventive checkups.", WEEK, MORNING),
    ("Dr. Rahul Sharma", "General Medicine", "Diabetologist", "MD, Dip. Diabetology", 12, 500, "102-B",
     "Diabetes, thyroid and lifestyle disease management.", ["Mon", "Wed", "Fri", "Sat"], EVENING),
    ("Dr. Shreya Bansal", "General Medicine", "Internal Medicine Specialist", "MD (Medicine)", 8, 450, "103-A",
     "Fever, infections and chronic illness care.", ["Tue", "Thu", "Fri"], FULL),
    ("Dr. Harish Nambiar", "General Medicine", "Geriatric Physician", "MD (Medicine)", 14, 550, "104-C",
     "Elderly care and chronic disease management.", ["Mon", "Tue", "Wed"], MORNING),

    # ---- ENT
    ("Dr. Sunil Chopra", "ENT", "ENT Surgeon", "MS (ENT)", 14, 600, "501-A",
     "Sinus, tonsil and ear surgeries.", WEEK, MORNING),
    ("Dr. Tanvi Deshmukh", "ENT", "Audiologist & ENT", "MS (ENT), DNB", 9, 550, "502-B",
     "Hearing loss, vertigo and balance disorders.", ["Mon", "Wed", "Fri", "Sat"], EVENING),
    ("Dr. Rajesh Nair", "ENT", "Head & Neck Specialist", "MS, MCh (ENT)", 12, 700, "503-A",
     "Thyroid, throat and voice disorders.", ["Tue", "Thu", "Sat"], FULL),
    ("Dr. Aisha Khan", "ENT", "Pediatric ENT Specialist", "MS (ENT)", 7, 500, "504-C",
     "Ear infections and throat problems in children.", ["Mon", "Tue", "Thu"], MORNING),

    # ---- Gynecology
    ("Dr. Shalini Rao", "Gynecology", "Obstetrician", "MD, DGO", 15, 700, "601-A",
     "Pregnancy care and safe delivery.", WEEK, MORNING),
    ("Dr. Pallavi Joshi", "Gynecology", "Fertility Specialist", "MD, DNB (OBG)", 11, 800, "602-B",
     "Infertility evaluation and IVF counselling.", ["Mon", "Wed", "Fri"], EVENING),
    ("Dr. Neelam Saxena", "Gynecology", "Gynecologic Surgeon", "MS (OBG)", 13, 750, "603-A",
     "Laparoscopic and gynecologic surgeries.", ["Tue", "Thu", "Sat"], FULL),
    ("Dr. Rekha Menon", "Gynecology", "Women's Health Physician", "MBBS, DGO", 8, 550, "604-C",
     "PCOS, menopause and routine women's health.", ["Mon", "Tue", "Fri"], MORNING),

    # ---- Ophthalmology
    ("Dr. Anil Kapoor", "Ophthalmology", "Cataract Surgeon", "MS (Ophthalmology)", 16, 650, "701-A",
     "Cataract and lens implant surgery.", WEEK, MORNING),
    ("Dr. Swati Pandey", "Ophthalmology", "Retina Specialist", "MS, FRCS (Ophth)", 10, 800, "702-B",
     "Diabetic eye disease and retinal care.", ["Mon", "Wed", "Fri"], EVENING),
    ("Dr. Mohit Arora", "Ophthalmology", "Pediatric Ophthalmologist", "MS (Ophthalmology)", 9, 600, "703-A",
     "Squint, lazy eye and children's vision.", ["Tue", "Thu", "Sat"], FULL),
    ("Dr. Lata Iyer", "Ophthalmology", "Cornea & Refractive Specialist", "MS, DNB (Ophth)", 12, 700, "704-C",
     "LASIK, glasses and contact lens consultation.", ["Mon", "Tue", "Thu"], MORNING),

    # ---- Dentistry
    ("Dr. Rohit Mehra", "Dentistry", "General Dentist", "BDS, MDS", 8, 400, "801-A",
     "Checkups, cleaning and fillings.", WEEK, MORNING),
    ("Dr. Simran Kaur", "Dentistry", "Orthodontist", "BDS, MDS (Orthodontics)", 10, 600, "802-B",
     "Braces, aligners and smile correction.", ["Mon", "Wed", "Fri", "Sat"], EVENING),
    ("Dr. Vivek Joshi", "Dentistry", "Endodontist", "BDS, MDS (Endodontics)", 9, 550, "803-A",
     "Root canal and tooth-saving treatments.", ["Tue", "Thu", "Sat"], FULL),
    ("Dr. Priyanka Shah", "Dentistry", "Oral Surgeon", "BDS, MDS (Oral Surgery)", 11, 700, "804-C",
     "Wisdom tooth removal and dental implants.", ["Mon", "Tue", "Thu"], MORNING),
]


def make_email(name):
    parts = name.replace("Dr. ", "").lower().split()
    return f"{parts[0]}.{parts[-1]}@medicare.local"


def seed():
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

        # Upsert departments without wiping existing collections
        for dept in DEPARTMENTS:
            db.departments.update_one({"slug": dept["slug"]}, {"$set": dept}, upsert=True)

        # Demo patient + admin (preserved if already present)
        db.users.update_one(
            {"email": "patient@medicare.local"},
            {
                "$setOnInsert": {
                    "full_name": "Ananya Sharma",
                    "email": "patient@medicare.local",
                    "phone": "9876543210",
                    "password_hash": generate_password_hash("Patient@123"),
                    "role": "patient",
                    "gender": "Female",
                    "age": 28,
                    "created_at": now,
                }
            },
            upsert=True,
        )
        db.users.update_one(
            {"email": "admin@medicare.local"},
            {
                "$setOnInsert": {
                    "full_name": "Hospital Admin",
                    "email": "admin@medicare.local",
                    "phone": "9876500000",
                    "password_hash": generate_password_hash("Admin@123"),
                    "role": "admin",
                    "gender": "Male",
                    "age": 40,
                    "created_at": now,
                }
            },
            upsert=True,
        )

        # Doctors: one login account + one doctor profile each (upserted safely)
        doctor_hash = generate_password_hash("Doctor@123")
        phone = 9811100000
        for (name, dept, spec, qual, exp, fee, room, bio, days, slots) in DOCTOR_ROWS:
            phone += 1
            email = make_email(name)
            db.users.update_one(
                {"email": email},
                {
                    "$setOnInsert": {
                        "full_name": name,
                        "email": email,
                        "phone": str(phone),
                        "password_hash": doctor_hash,
                        "role": "doctor",
                        "gender": "",
                        "age": 30 + exp,
                        "created_at": now,
                    }
                },
                upsert=True,
            )
            user = db.users.find_one({"email": email})
            db.doctors.update_one(
                {"user_id": user["_id"]},
                {
                    "$set": {
                        "user_id": user["_id"],
                        "name": name,
                        "department": dept,
                        "specialization": spec,
                        "qualification": qual,
                        "experience_years": exp,
                        "consultation_fee": fee,
                        "room_number": room,
                        "bio": bio,
                        "available_days": days,
                        "slots": slots,
                        "is_active": True,
                    }
                },
                upsert=True,
            )

        print("Seeded local MongoDB successfully!")
        print(f"  Departments: {db.departments.count_documents({})}")
        print(f"  Doctors:     {db.doctors.count_documents({})}")
        print("Demo logins:")
        print("  Patient -> patient@medicare.local / Patient@123")
        print("  Doctor  -> aarav.mehta@medicare.local / Doctor@123")
        print("  Admin   -> admin@medicare.local / Admin@123")


if __name__ == "__main__":
    seed()