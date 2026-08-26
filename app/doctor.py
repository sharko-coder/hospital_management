"""
doctor.py — all database logic specific to the doctor portal:
viewing their appointments, updating appointment status, viewing/adding
to a patient's medical history, and uploading prescriptions/reports.
"""

import os
from db import run_query

UPLOAD_DIR = "uploads"


# ---------------------------------------------------------------------
# Appointments
# ---------------------------------------------------------------------

def get_doctor_appointments(doctor_id):
    """All appointments for this doctor, with patient info joined in."""
    query = """
        SELECT a.appointment_id, a.appointment_date, a.appointment_time, a.reason,
               a.status, a.urgency,
               p.patient_id, p.name AS patient_name, p.phone AS patient_phone,
               p.email AS patient_email, p.dob, p.gender, p.blood_group
        FROM appointments a
        JOIN patients p ON a.patient_id = p.patient_id
        WHERE a.doctor_id = %s
        ORDER BY a.appointment_date DESC, a.appointment_time DESC
    """
    return run_query(query, (doctor_id,), fetch=True) or []


def update_appointment_status(appointment_id, doctor_id, new_status):
    query = """
        UPDATE appointments
        SET status = %s
        WHERE appointment_id = %s AND doctor_id = %s
    """
    run_query(query, (new_status, appointment_id, doctor_id))


# ---------------------------------------------------------------------
# Patient medical history (doctor view + doctor-added entries)
# ---------------------------------------------------------------------

def get_patient_medical_history(patient_id):
    query = """
        SELECT h.history_id, h.condition_name, h.diagnosis_date, h.notes, h.created_at,
               doc.name AS added_by_doctor
        FROM medical_history h
        LEFT JOIN doctors doc ON h.added_by_doctor_id = doc.doctor_id
        WHERE h.patient_id = %s
        ORDER BY h.diagnosis_date DESC
    """
    return run_query(query, (patient_id,), fetch=True) or []


def add_doctor_history_entry(patient_id, doctor_id, condition_name, diagnosis_date, notes):
    query = """
        INSERT INTO medical_history (patient_id, condition_name, diagnosis_date, notes, added_by_doctor_id)
        VALUES (%s, %s, %s, %s, %s)
    """
    return run_query(query, (patient_id, condition_name, diagnosis_date, notes, doctor_id))


# ---------------------------------------------------------------------
# Prescriptions & reports (file upload)
# ---------------------------------------------------------------------

def _save_uploaded_file(uploaded_file, subfolder, appointment_id):
    """Saves a Streamlit UploadedFile to disk and returns its path."""
    folder = os.path.join(UPLOAD_DIR, subfolder)
    os.makedirs(folder, exist_ok=True)

    ext = os.path.splitext(uploaded_file.name)[1]
    filename = f"appt{appointment_id}_{uploaded_file.name}".replace(" ", "_")
    filepath = os.path.join(folder, filename)

    with open(filepath, "wb") as f:
        f.write(uploaded_file.getbuffer())

    return filepath


def upload_prescription(appointment_id, doctor_id, patient_id, uploaded_file, medicines, notes):
    file_path = None
    if uploaded_file is not None:
        file_path = _save_uploaded_file(uploaded_file, "prescriptions", appointment_id)

    query = """
        INSERT INTO prescriptions (appointment_id, doctor_id, patient_id, file_path, medicines, notes)
        VALUES (%s, %s, %s, %s, %s, %s)
    """
    return run_query(query, (appointment_id, doctor_id, patient_id, file_path, medicines, notes))


def upload_report(appointment_id, doctor_id, patient_id, uploaded_file, report_type):
    file_path = _save_uploaded_file(uploaded_file, "reports", appointment_id)

    query = """
        INSERT INTO reports (appointment_id, doctor_id, patient_id, report_type, file_path)
        VALUES (%s, %s, %s, %s, %s)
    """
    return run_query(query, (appointment_id, doctor_id, patient_id, report_type, file_path))


def get_prescriptions_for_appointment(appointment_id):
    query = "SELECT * FROM prescriptions WHERE appointment_id = %s ORDER BY created_at DESC"
    return run_query(query, (appointment_id,), fetch=True) or []


def get_reports_for_appointment(appointment_id):
    query = "SELECT * FROM reports WHERE appointment_id = %s ORDER BY uploaded_at DESC"
    return run_query(query, (appointment_id,), fetch=True) or []


# ---------------------------------------------------------------------
# Structured availability management
# ---------------------------------------------------------------------

DAYS_OF_WEEK = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def get_availability_blocks(doctor_id):
    query = """
        SELECT availability_id, day_of_week, start_time, end_time, slot_minutes
        FROM doctor_availability
        WHERE doctor_id = %s
        ORDER BY FIELD(day_of_week, 'Mon','Tue','Wed','Thu','Fri','Sat','Sun'), start_time
    """
    return run_query(query, (doctor_id,), fetch=True) or []


def add_availability_block(doctor_id, day_of_week, start_time, end_time, slot_minutes):
    query = """
        INSERT INTO doctor_availability (doctor_id, day_of_week, start_time, end_time, slot_minutes)
        VALUES (%s, %s, %s, %s, %s)
    """
    return run_query(query, (doctor_id, day_of_week, start_time, end_time, slot_minutes))


def delete_availability_block(availability_id, doctor_id):
    query = "DELETE FROM doctor_availability WHERE availability_id = %s AND doctor_id = %s"
    run_query(query, (availability_id, doctor_id))


# ---------------------------------------------------------------------
# Reviews (doctor-facing view)
# ---------------------------------------------------------------------

def get_doctor_reviews(doctor_id):
    query = """
        SELECT r.rating, r.comment, r.created_at, p.name AS patient_name
        FROM reviews r
        JOIN patients p ON r.patient_id = p.patient_id
        WHERE r.doctor_id = %s
        ORDER BY r.created_at DESC
    """
    return run_query(query, (doctor_id,), fetch=True) or []


# ---------------------------------------------------------------------
# Doctor profile
# ---------------------------------------------------------------------

def get_doctor_profile(doctor_id):
    query = """
        SELECT d.*, dept.name AS department_name
        FROM doctors d
        JOIN departments dept ON d.department_id = dept.department_id
        WHERE d.doctor_id = %s
    """
    return run_query(query, (doctor_id,), fetch_one=True)


def update_doctor_profile(doctor_id, phone, specialization, experience_years, bio):
    query = """
        UPDATE doctors
        SET phone = %s, specialization = %s, experience_years = %s, bio = %s
        WHERE doctor_id = %s
    """
    run_query(query, (phone, specialization, experience_years, bio, doctor_id))
