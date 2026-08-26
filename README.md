# Hospital Management System — Day 1: Database Setup

## Stack
- Frontend: Streamlit (Python)
- Backend/DB: MySQL
- Files: `database/schema.sql`, `database/seed_departments.sql`

## Setup steps

1. **Install MySQL** (if not already installed)
   - Easiest option: install [XAMPP](https://www.apachefriends.org/) or [MySQL Community Server](https://dev.mysql.com/downloads/mysql/) directly.
   - Note down your MySQL root username/password — you'll need it in Day 2 for the Python app to connect.

2. **Create the database and tables**
   Open a terminal (or MySQL Workbench / phpMyAdmin) and run:
   ```bash
   mysql -u root -p < database/schema.sql
   ```
   This creates the `hospital_management` database and all 7 tables.

3. **Seed the departments**
   ```bash
   mysql -u root -p < database/seed_departments.sql
   ```
   This adds 6 starter departments: Cardiology, Oncology, Neurology, Orthopedics, Dermatology, General Medicine.

4. **Verify**
   ```sql
   USE hospital_management;
   SHOW TABLES;
   SELECT * FROM departments;
   ```
   You should see 7 tables and 6 department rows.

## Schema overview

| Table | Purpose |
|---|---|
| `departments` | Cardiology, Oncology, etc. |
| `doctors` | Doctor accounts, linked to a department |
| `patients` | Patient accounts |
| `appointments` | Booking hub — links patient + doctor + date/time/status |
| `medical_history` | Patient's past conditions (self-reported or doctor-added) |
| `prescriptions` | Doctor-uploaded prescription per appointment |
| `reports` | Doctor-uploaded lab reports/scans per appointment |

Key design decisions:
- `appointments` has a `UNIQUE(doctor_id, appointment_date, appointment_time)` constraint — this **prevents double-booking a doctor's slot automatically at the DB level**, no extra app logic needed.
- `status` (Pending/Confirmed/Completed/Cancelled) tracks the appointment lifecycle — doctors will move it forward as they interact with a patient.
- `urgency` field is there for when the Day-6 chatbot flags a booking as High priority.
- Passwords are never stored in plain text — the `password_hash` columns will be filled using `bcrypt` from the Python app (Day 2), not by this seed script.

## Next: Day 2
Build `app/auth.py` — registration and login for both patients and doctors, with password hashing and `st.session_state`-based sessions.
