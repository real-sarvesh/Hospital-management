# Starc Hospital — Automated & Integration Testing Report

**Project:** Starc Hospital — Doctor Appointment & Hospital Management Website  
**Repository:** https://github.com/real-sarvesh/Hospital-management (`main`, commit `68dd96b`)  
**Test Execution Date:** 2026-12-04 11:05 IST  
**Environment:** Python 3.12 (`.venv`), Flask 3.1.0, PyMongo 4.10.1, Local MongoDB (`mongodb://localhost:27017/`, database: `medicare_hospital`)

---

## 1. Executive Summary

| Check Suite | Scope Covered | Result | Exit Code |
|---|---|---|---|
| **Python Syntax Check (`py_compile`)** | All core modules, Blueprints, `run.py`, `seed.py` | **PASSED** | `0` |
| **Directory & Public Flows (`test_doctors.py`)** | Public routes, multi-filter search, regex escaping, doctor detail, availability API, patient login | **PASSED** (`departments=10, doctors=40`) | `0` |
| **Appointments & Role Guards (`test_appointments.py`)** | Auth redirects, booking, live slot removal, double-booking prevention, slip, reschedule, cancel, role blocking | **PASSED** | `0` |
| **Full 4-Module E2E (`test_full_e2e.py`)** | Static assets, Starc branding, `?date=&slot=` prefill, patient booking → doctor completion & notes → patient notes view → admin CRUD | **PASSED** | `0` |
| **Live Database Verification (`check_db.py`)** | Live MongoDB document counts & persisted appointment records | **VERIFIED** | `0` |

**Overall Verdict:** **PASS** — All 4 modules (`main`/`auth`, `doctors`, `appointments`, `admin`) and MongoDB persistence verified with zero failing assertions.

---

## 2. Static & Syntax Verification

Compiled all Python source files with `python -m py_compile` (exit code `0`, no errors):
- `run.py`, `seed.py`
- `app/__init__.py`, `app/config.py`, `app/db.py`
- `app/main/routes.py`
- `app/auth/routes.py`, `app/auth/decorators.py`
- `app/doctors/routes.py`
- `app/appointments/routes.py`
- `app/admin/routes.py`

---

## 3. Detailed Functional Test Cases (Verified via Flask `test_client()` + Live MongoDB)

### 3.1 Public Pages & Branding (Person 1)
| ID | Test Case | Endpoint / Action | Expected Result | Status |
|---|---|---|---|---|
| TC-01 | Homepage renders with Starc Hospital branding | `GET /` | HTTP `200`, contains `Starc Hospital` and hero slide paths | **PASS** |
| TC-02 | Emergency & Campus page renders | `GET /contact` | HTTP `200` | **PASS** |
| TC-03 | Static logo, hospital slides, and doctor portraits load | `GET /static/images/*` (`starc-logo.svg`, `hospital-slide-1..3.jpg`, `doctor-male-1..2.jpg`, `doctor-female-1..2.jpg`) | HTTP `200` for all 8 assets | **PASS** |

### 3.2 Authentication & Role-Based Access Control (Person 1)
| ID | Test Case | Endpoint / Action | Expected Result | Status |
|---|---|---|---|---|
| TC-04 | Unauthenticated user blocked from patient dashboard & booking | `GET /appointments/`, `GET /appointments/book` | HTTP `302` redirect to `/auth/login` | **PASS** |
| TC-05 | Patient login succeeds and redirects to dashboard | `POST /auth/login` (`patient@medicare.local`) | HTTP `200` after redirect, renders `My appointments` | **PASS** |
| TC-06 | Logged-in user can view profile page | `GET /auth/profile` | HTTP `200` | **PASS** |
| TC-07 | Patient blocked from Doctor/Admin Portal | `GET /admin/` as `patient` | Redirects with `"You do not have permission"` | **PASS** |
| TC-08 | Admin blocked from Patient Portal | `GET /appointments/` as `admin` | Redirects with `"You do not have permission"` | **PASS** |

### 3.3 Doctor Directory, Filters & Live Availability (Person 2)
| ID | Test Case | Endpoint / Action | Expected Result | Status |
|---|---|---|---|---|
| TC-09 | Doctor directory & departments directory load | `GET /doctors/`, `GET /doctors/departments` | HTTP `200`, renders `Book Appointment` CTA and doctor portraits | **PASS** |
| TC-10 | Combined search and filters work | `GET /doctors/?search=Aarav&department=Cardiology&max_fee=800&available_day=Mon&min_experience=5` | HTTP `200`, includes `Dr. Aarav Mehta` | **PASS** |
| TC-11 | Special regex characters in search do not crash query | `GET /doctors/?search=Dr.(` | HTTP `200` (escaped safely via `re.escape`) | **PASS** |
| TC-12 | Doctor profile & invalid ObjectId handling | `GET /doctors/<id>`, `GET /doctors/not-an-objectid` | HTTP `200` for valid doctor, `404` for invalid ID | **PASS** |
| TC-13 | Availability API validates dates & schedule days | `GET /doctors/<id>/availability?date=...` (`bad`, Monday `2026-12-07`, Sunday `2026-12-06`) | `400` on invalid date; `200` with open slots on Mon; `200` with `[]` on Sun | **PASS** |

### 3.4 Appointment Booking, Reschedule, Cancel & Slip (Person 3)
| ID | Test Case | Endpoint / Action | Expected Result | Status |
|---|---|---|---|---|
| TC-14 | Booking page supports date/slot query prefill | `GET /appointments/book/<id>?date=2026-12-07&slot=10:00` | HTTP `200`, pre-populates `2026-12-07` and `10:00` | **PASS** |
| TC-15 | Patient books appointment & slot disappears from availability | `POST /appointments/book/<id>` (`2026-12-07`, `09:30`) | Appointment saved (`status: pending`); `09:30` moves from `available_slots` to `booked_slots` | **PASS** |
| TC-16 | Double-booking the same doctor/date/slot is blocked | Second `POST /appointments/book/<id>` (`2026-12-07`, `09:30`) | Rejected with `"no longer available"` | **PASS** |
| TC-17 | Printable appointment slip renders | `GET /appointments/<appt_id>/slip` | HTTP `200`, renders `Appointment slip` | **PASS** |
| TC-18 | Reschedule updates slot & frees previous slot | `POST /appointments/<appt_id>/reschedule` (`10:00`) | `09:30` returns to `available_slots`; `10:00` becomes booked | **PASS** |
| TC-19 | Cancel updates status & frees slot | `POST /appointments/<appt_id>/cancel` | Flash `"Appointment cancelled."`; `10:00` returns to `available_slots` | **PASS** |

### 3.5 Doctor Portal & Hospital Admin Panel (Person 4)
| ID | Test Case | Endpoint / Action | Expected Result | Status |
|---|---|---|---|---|
| TC-20 | Doctor logs in, views patient queue, completes visit & adds notes | `POST /admin/doctor/appointments/<appt_id>/update` (`completed` + `doctor_notes`) | Saved in MongoDB; patient sees `doctor_notes` on `/appointments/` and `/appointments/<id>/slip` | **PASS** |
| TC-21 | Doctor updates OPD schedule & fee | `POST /admin/doctor/availability` | Schedule and consultation details updated cleanly | **PASS** |
| TC-22 | Admin adds and deletes a department | `POST /admin/departments/add`, `POST /admin/departments/<id>/delete` | Department added and deleted cleanly | **PASS** |
| TC-23 | Admin adds, edits, and toggles doctor active state | `POST /admin/doctors/add`, `GET/POST /admin/doctors/<id>/edit`, `POST /admin/doctors/<id>/toggle` | Doctor created, updated, and deactivated cleanly | **PASS** |

---

## 4. Live MongoDB Database Verification

Observed directly against `medicare_hospital` (`mongodb://localhost:27017/`):
- `users`: **42** documents
- `departments`: **10** documents
- `doctors`: **40** documents
- `appointments`: **2** persisted user bookings at time of snapshot:
  1. `Ananya Sharma` — `Dr. Aarav Mehta` (`2026-12-03` at `10:30`, status: `pending`, `_id`: `6b1190bbb863662065f21d16`)
  2. `Ananya Sharma` — `Dr. Alok Trivedi` (`2026-12-04` at `10:30`, status: `pending`, `_id`: `6b12427fb037f7f0977d0481`)

---

## 5. Manual Browser Defects Found & Resolved During QA

1. **Password Reveal Overlap (Fixed in `e359ab3`):** Windows browsers rendered a native `::-ms-reveal` eye icon over the custom `Show` button in `app/static/css/auth.css`. Suppressed the native icon, added `padding-right: 64px`, and added `Show`/`Hide` toggles across registration and profile forms.
2. **Homepage Hero & Section Proportions (Fixed in `873b96b`, `08ad13a`, `76fe69b`, `8d7e267`):** Replaced initial cluttered sections with a full-viewport 3-photo auto-rotating hero, compact pill navbar, scaled lower sections, and `3:4` doctor portrait framing.
3. **Contact Page Hospital Photo Cropping (Fixed in `e3083db`):** Replaced the thin `240px` full-width strip on `/contact` with a `16:10` split card so the full hospital entrance displays cleanly.
4. **Doctor Portal Queue Table Width (Fixed in `e359ab3`):** Added `.queue-update-form` (`min-width: 240px`) in `app/static/css/admin.css` so appointment status/notes forms stay readable on tablet screens.
