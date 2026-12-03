# Starc Hospital — Doctor Appointment & Hospital Management Website

A 4-person Web Technology team project built with **Python (Flask)**, **MongoDB (Local via PyMongo)**, and **HTML / CSS / JavaScript**, designed with a **White & Premium Red** editorial hospital interface.

Repository: https://github.com/real-sarvesh/Hospital-management

---

## Tech Stack
- **Backend:** Python 3.12 + Flask 3.1 (modular Blueprints: `main`, `auth`, `doctors`, `appointments`, `admin`)
- **Database:** Local MongoDB (`mongodb://localhost:27017/`, database: `medicare_hospital`) via PyMongo 4.10
- **Frontend:** HTML5, CSS3, Vanilla JavaScript (Jinja2 templates, responsive across desktop & mobile)
- **Typography & Branding:** `Newsreader` (editorial serif) + `Plus Jakarta Sans`, custom Starc Hospital SVG emblem (`starc-logo.svg`), clinical SVG icons, and documentary hospital & doctor photography
- **Auth:** Session-based authentication with Werkzeug password hashing and `@login_required` / `@role_required` decorators

---

## Implemented Modules & 4-Person Work Distribution

| Teammate | Module | Implemented Features | Owned Files |
|---|---|---|---|
| **Person 1** | **Auth, Landing & Shared Layout** | Full-bleed 3-photo auto-rotating hospital hero, floating pill navbar, Emergency & Campus page (`/contact`), patient registration, multi-role login/logout, profile & password management, DB indexes & seed script | `app/main/`, `app/auth/`, `app/templates/base.html`, `app/templates/macros/icons.html`, `app/templates/main/`, `app/templates/auth/`, `app/static/css/base.css`, `landing.css`, `auth.css`, `app/static/images/` |
| **Person 2** | **Doctor Directory & Availability** | Directory of 40 doctors across 10 departments (`/doctors/`), search & filters (name, department, max fee, OPD day, min experience), departments directory (`/doctors/departments`), doctor profile (`/doctors/<id>`) with clickable live OPD slot availability (`/doctors/<id>/availability`) | `app/doctors/`, `app/templates/doctors/`, `app/static/css/doctors.css` |
| **Person 3** | **Booking & Patient Dashboard** | Appointment booking (`/appointments/book` & `/appointments/book/<doctor_id>` with date/slot prefill and double-booking prevention), patient upcoming & past dashboard (`/appointments/`), reschedule & cancel flows, doctor notes display, printable appointment slip (`/appointments/<id>/slip`) | `app/appointments/`, `app/templates/appointments/`, `app/static/css/appointments.css` |
| **Person 4** | **Doctor Portal & Admin Panel** | Doctor queue portal (`/admin/` for `doctor` role) to filter visits, update status (`pending`/`confirmed`/`completed`/`cancelled`), add `doctor_notes`, and update OPD schedule/fee; Hospital Admin panel (`/admin/` for `admin` role) with KPIs, appointment status updates, add/edit/activate-deactivate doctors, and add/delete departments | `app/admin/`, `app/templates/admin/`, `app/static/css/admin.css` |

---

## Project Structure

```text
wtproject/
├── .env.example
├── .gitignore
├── README.md
├── requirements.txt
├── run.py
├── seed.py
└── app/
    ├── __init__.py          # App factory, blueprint registration, doctor_photo_url helper
    ├── config.py            # Environment config (MONGO_URI, MONGO_DB_NAME, SECRET_KEY)
    ├── db.py                # PyMongo client, DB helpers, index creation
    ├── main/                # Landing page & emergency/campus info
    ├── auth/                # Register, login, logout, profile, decorators
    ├── doctors/             # Doctor directory, filters, profile, availability API, departments
    ├── appointments/        # Booking, patient dashboard, reschedule, cancel, slip
    ├── admin/               # Doctor Portal & Hospital Admin Panel
    ├── static/
    │   ├── css/             # base.css, landing.css, doctors.css, auth.css, appointments.css, admin.css
    │   ├── images/          # starc-logo.svg, hospital-slide-1..3.jpg, doctor portraits
    │   └── js/              # main.js (navbar scroll/toggle, flash dismiss, password reveal)
    └── templates/           # Jinja2 templates per module + macros/icons.html
```

---

## MongoDB Collections Schema

1. **`users`** — `_id`, `full_name`, `email` (unique index), `phone`, `password_hash`, `role` (`patient | doctor | admin`), `gender`, `age`, `created_at`
2. **`departments`** — `_id`, `name`, `slug` (unique index), `description`, `icon`
3. **`doctors`** — `_id`, `user_id` (links to `users._id`), `name`, `department`, `specialization`, `qualification`, `experience_years`, `consultation_fee`, `room_number`, `bio`, `available_days`, `slots`, `is_active`
4. **`appointments`** — `_id`, `patient_id`, `patient_name`, `doctor_id`, `doctor_name`, `department`, `appointment_date` (`YYYY-MM-DD`), `time_slot` (`HH:MM`), `reason`, `status` (`pending | confirmed | completed | cancelled`), `doctor_notes`, `created_at`, `updated_at`

---

## Setup & Run Instructions

### 1. Start Local MongoDB
Make sure **MongoDB Community Server** is installed and running on `mongodb://localhost:27017/`.
```powershell
net start MongoDB
```

### 2. Clone & Install Dependencies
```powershell
git clone https://github.com/real-sarvesh/Hospital-management.git
cd Hospital-management
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

### 3. Seed Sample Data (10 Departments, 40 Doctors, Demo Logins)
`seed.py` uses safe `upsert` operations so re-running it never deletes registered patients or booked appointments:
```powershell
python seed.py
```

Demo accounts created by `seed.py`:
- **Patient:** `patient@medicare.local` / `Patient@123`
- **Doctor:** `aarav.mehta@medicare.local` / `Doctor@123`
- **Admin:** `admin@medicare.local` / `Admin@123`

### 4. Start the Website
```powershell
python run.py
```
Open **http://127.0.0.1:5000** in your browser.

---

## Inspecting Stored Data in MongoDB
Using `mongosh`:
```javascript
use medicare_hospital
show collections
db.users.countDocuments()
db.doctors.countDocuments()
db.departments.countDocuments()
db.appointments.find().pretty()
```
Or open **MongoDB Compass** and connect to `mongodb://localhost:27017` → `medicare_hospital`.
