# MediCare Hospital — Doctor Appointment Website

A 4-person Web Technology team project built with **Python (Flask)**, **MongoDB (Local via PyMongo)**, and **HTML / CSS / JavaScript**.

---

## Tech Stack
- **Backend:** Python 3.12 + Flask (modular Blueprints)
- **Database:** Local MongoDB (`mongodb://localhost:27017/`, database: `medicare_hospital`)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript (Jinja2 templates)
- **Auth:** Session-based authentication with Werkzeug password hashing

---

## Team Work Distribution (1 Blueprint per Person)

| Teammate | Role | Owned Folders & Files |
|---|---|---|
| **Person 1** | Auth, Landing Page & Shared Layout | `app/main/`, `app/auth/`, `app/templates/base.html`, `app/templates/main/`, `app/templates/auth/`, `app/static/css/base.css`, `landing.css`, `auth.css` |
| **Person 2** | Doctor Directory, Search & Availability | `app/doctors/`, `app/templates/doctors/`, `app/static/css/doctors.css` |
| **Person 3** | Appointment Booking & Patient Dashboard | `app/appointments/`, `app/templates/appointments/`, `app/static/css/appointments.css` |
| **Person 4** | Doctor Portal & Admin Panel | `app/admin/`, `app/templates/admin/`, `app/static/css/admin.css` |

---

## MongoDB Collections Schema (Shared Contract)

1. **`users`**
   ```json
   {
     "_id": "ObjectId",
     "full_name": "Ananya Sharma",
     "email": "ananya@example.com",
     "phone": "9876543210",
     "password_hash": "...",
     "role": "patient | doctor | admin",
     "gender": "Female",
     "age": 28,
     "created_at": "ISODate"
   }
   ```
2. **`departments`**
   ```json
   {
     "_id": "ObjectId",
     "name": "Cardiology",
     "slug": "cardiology",
     "description": "Heart & vascular care",
     "icon": "heart"
   }
   ```
3. **`doctors`**
   ```json
   {
     "_id": "ObjectId",
     "user_id": "ObjectId (links to users._id)",
     "name": "Dr. Aarav Mehta",
     "department": "Cardiology",
     "specialization": "Interventional Cardiologist",
     "qualification": "MD, DM (Cardiology)",
     "experience_years": 12,
     "consultation_fee": 700,
     "room_number": "204-B",
     "bio": "...",
     "available_days": ["Mon", "Tue", "Wed", "Thu", "Fri"],
     "slots": ["09:30", "10:00", "10:30", "11:00", "16:00", "16:30"],
     "is_active": true
   }
   ```
4. **`appointments`**
   ```json
   {
     "_id": "ObjectId",
     "patient_id": "ObjectId",
     "patient_name": "Ananya Sharma",
     "doctor_id": "ObjectId",
     "doctor_name": "Dr. Aarav Mehta",
     "department": "Cardiology",
     "appointment_date": "2026-12-10",
     "time_slot": "10:00",
     "reason": "Chest checkup",
     "status": "pending | confirmed | completed | cancelled",
     "doctor_notes": "",
     "created_at": "ISODate"
   }
   ```

---

## Setup Instructions (For Every Teammate)

### 1. Start Local MongoDB
Make sure **MongoDB Community Server** is installed and running locally on `mongodb://localhost:27017/`.
- Windows service check: `net start MongoDB` (or open MongoDB Compass and connect to `mongodb://localhost:27017`).

### 2. Clone & Create Virtual Environment
```bash
git clone <your-repo-url>
cd wtproject
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Install dependencies:
pip install -r requirements.txt
```

### 3. Configure Environment
```bash
copy .env.example .env
```

### 4. Seed Sample Data (Departments, Doctors, Demo Users)
```bash
python seed.py
```
Demo accounts created by `seed.py`:
- **Patient:** `patient@medicare.local` / `Patient@123`
- **Doctor:** `aarav.mehta@medicare.local` / `Doctor@123`
- **Admin:** `admin@medicare.local` / `Admin@123`

### 5. Run the App
```bash
python run.py
```
Open `http://127.0.0.1:5000` in your browser.

---

## Git Workflow for the Team
1. Never push directly to `main`.
2. Create a branch for your module:
   - Person 2: `git checkout -b feat/doctors`
   - Person 3: `git checkout -b feat/appointments`
   - Person 4: `git checkout -b feat/admin-portal`
3. Only edit files inside your own blueprint folder & template folder to avoid merge conflicts.
4. Open a Pull Request into `dev` (or `main`) after testing locally.
