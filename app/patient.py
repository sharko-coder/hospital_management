"""
patient.py — all database logic specific to the patient portal:
browsing departments/doctors, booking appointments, viewing
appointment history, medical history, reports/prescriptions,
profile editing, structured slot booking, and reviews.
"""

from datetime import datetime, timedelta
from db import run_query


# ---------------------------------------------------------------------
# Departments & doctors
# ---------------------------------------------------------------------

def get_all_departments():
    query = "SELECT department_id, name, description FROM departments ORDER BY name"
    return run_query(query, fetch=True) or []


def get_doctors_by_department(department_id):
    query = """
        SELECT doctor_id, name, email, phone, specialization,
               experience_years, available_days, available_time
        FROM doctors
        WHERE department_id = %s
        ORDER BY name
    """
    return run_query(query, (department_id,), fetch=True) or []


def get_doctor_by_id(doctor_id):
    query = "SELECT * FROM doctors WHERE doctor_id = %s"
    return run_query(query, (doctor_id,), fetch_one=True)


# ---------------------------------------------------------------------
# Appointments
# ---------------------------------------------------------------------

def is_slot_taken(doctor_id, appointment_date, appointment_time, exclude_appointment_id=None):
    query = """
        SELECT appointment_id FROM appointments
        WHERE doctor_id = %s AND appointment_date = %s AND appointment_time = %s
          AND status != 'Cancelled'
    """
    params = [doctor_id, appointment_date, appointment_time]
    if exclude_appointment_id:
        query += " AND appointment_id != %s"
        params.append(exclude_appointment_id)

    row = run_query(query, tuple(params), fetch_one=True)
    return row is not None


def book_appointment(patient_id, doctor_id, appointment_date, appointment_time, reason):
    if is_slot_taken(doctor_id, appointment_date, appointment_time):
        return False, "That time slot is already booked. Please choose a different time."

    query = """
        INSERT INTO appointments (patient_id, doctor_id, appointment_date, appointment_time, reason, status)
        VALUES (%s, %s, %s, %s, %s, 'Pending')
    """
    new_id = run_query(query, (patient_id, doctor_id, appointment_date, appointment_time, reason))

    if new_id is None:
        return False, "Something went wrong while booking. Please try again."
    return True, new_id


def get_patient_appointments(patient_id):
    """All appointments for a patient, most recent first, with doctor + department info joined in."""
    query = """
        SELECT a.appointment_id, a.appointment_date, a.appointment_time, a.reason,
               a.status, a.urgency,
               d.doctor_id, d.name AS doctor_name, d.specialization,
               dept.name AS department_name
        FROM appointments a
        JOIN doctors d ON a.doctor_id = d.doctor_id
        JOIN departments dept ON d.department_id = dept.department_id
        WHERE a.patient_id = %s
        ORDER BY a.appointment_date DESC, a.appointment_time DESC
    """
    return run_query(query, (patient_id,), fetch=True) or []


def cancel_appointment(appointment_id, patient_id):
    """Patients can only cancel their own Pending/Confirmed appointments."""
    query = """
        UPDATE appointments
        SET status = 'Cancelled'
        WHERE appointment_id = %s AND patient_id = %s AND status IN ('Pending', 'Confirmed')
    """
    run_query(query, (appointment_id, patient_id))


def reschedule_appointment(appointment_id, patient_id, doctor_id, new_date, new_time):
    """Moves an existing Pending/Confirmed appointment to a new date/time,
    resetting status to Pending since the doctor should reconfirm."""
    if is_slot_taken(doctor_id, new_date, new_time, exclude_appointment_id=appointment_id):
        return False, "That time slot is already booked. Please choose a different time."

    query = """
        UPDATE appointments
        SET appointment_date = %s, appointment_time = %s, status = 'Pending'
        WHERE appointment_id = %s AND patient_id = %s AND status IN ('Pending', 'Confirmed')
    """
    run_query(query, (new_date, new_time, appointment_id, patient_id))
    return True, None


# ---------------------------------------------------------------------
# Medical history
# ---------------------------------------------------------------------

def get_medical_history(patient_id):
    query = """
        SELECT h.history_id, h.condition_name, h.diagnosis_date, h.notes, h.created_at,
               doc.name AS added_by_doctor
        FROM medical_history h
        LEFT JOIN doctors doc ON h.added_by_doctor_id = doc.doctor_id
        WHERE h.patient_id = %s
        ORDER BY h.diagnosis_date DESC
    """
    return run_query(query, (patient_id,), fetch=True) or []


def add_self_reported_history(patient_id, condition_name, diagnosis_date, notes):
    query = """
        INSERT INTO medical_history (patient_id, condition_name, diagnosis_date, notes, added_by_doctor_id)
        VALUES (%s, %s, %s, %s, NULL)
    """
    return run_query(query, (patient_id, condition_name, diagnosis_date, notes))


# ---------------------------------------------------------------------
# Reports & prescriptions (uploaded by doctors, viewed by patients)
# ---------------------------------------------------------------------

def get_prescriptions_for_appointment(appointment_id):
    query = "SELECT * FROM prescriptions WHERE appointment_id = %s ORDER BY created_at DESC"
    return run_query(query, (appointment_id,), fetch=True) or []


def get_reports_for_appointment(appointment_id):
    query = "SELECT * FROM reports WHERE appointment_id = %s ORDER BY uploaded_at DESC"
    return run_query(query, (appointment_id,), fetch=True) or []


# ---------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------

def get_patient_profile(patient_id):
    query = "SELECT * FROM patients WHERE patient_id = %s"
    return run_query(query, (patient_id,), fetch_one=True)


def update_patient_profile(patient_id, phone, address, blood_group,
                            emergency_contact_name, emergency_contact_phone):
    query = """
        UPDATE patients
        SET phone = %s, address = %s, blood_group = %s,
            emergency_contact_name = %s, emergency_contact_phone = %s
        WHERE patient_id = %s
    """
    run_query(query, (phone, address, blood_group,
                       emergency_contact_name, emergency_contact_phone, patient_id))


# ---------------------------------------------------------------------
# Structured slot booking
# ---------------------------------------------------------------------

def get_available_slots(doctor_id, appointment_date, exclude_appointment_id=None):
    """Returns a sorted list of datetime.time objects the doctor is free at."""
    weekday = appointment_date.strftime("%a")  # 'Mon', 'Tue', ...

    blocks = run_query(
        "SELECT start_time, end_time, slot_minutes FROM doctor_availability "
        "WHERE doctor_id = %s AND day_of_week = %s",
        (doctor_id, weekday), fetch=True
    ) or []

    if not blocks:
        return []

    booked_query = (
        "SELECT appointment_time FROM appointments "
        "WHERE doctor_id = %s AND appointment_date = %s AND status != 'Cancelled'"
    )
    booked_params = [doctor_id, appointment_date]
    if exclude_appointment_id:
        booked_query += " AND appointment_id != %s"
        booked_params.append(exclude_appointment_id)

    booked_rows = run_query(booked_query, tuple(booked_params), fetch=True) or []
    booked_times = {str(r["appointment_time"]) for r in booked_rows}

    slots = []
    for block in blocks:
        # MySQL TIME columns come back as timedelta via the connector; normalize to datetime
        start = (datetime.min + block["start_time"]).time() if hasattr(block["start_time"], "seconds") else block["start_time"]
        end = (datetime.min + block["end_time"]).time() if hasattr(block["end_time"], "seconds") else block["end_time"]

        current = datetime.combine(appointment_date, start)
        end_dt = datetime.combine(appointment_date, end)
        step = timedelta(minutes=block["slot_minutes"])

        while current < end_dt:
            t = current.time()
            if str(t) not in booked_times:
                slots.append(t)
            current += step

    return sorted(set(slots))


# ---------------------------------------------------------------------
# Reviews
# ---------------------------------------------------------------------

def has_reviewed(appointment_id):
    row = run_query("SELECT 1 FROM reviews WHERE appointment_id = %s", (appointment_id,), fetch_one=True)
    return row is not None


def submit_review(appointment_id, doctor_id, patient_id, rating, comment):
    query = """
        INSERT INTO reviews (appointment_id, doctor_id, patient_id, rating, comment)
        VALUES (%s, %s, %s, %s, %s)
    """
    return run_query(query, (appointment_id, doctor_id, patient_id, rating, comment))


def get_doctor_rating(doctor_id):
    """Returns (average_rating, review_count). average is None if no reviews yet."""
    row = run_query(
        "SELECT AVG(rating) AS avg_rating, COUNT(*) AS review_count "
        "FROM reviews WHERE doctor_id = %s",
        (doctor_id,), fetch_one=True
    )
    if not row or row["review_count"] == 0:
        return None, 0
    return round(float(row["avg_rating"]), 1), row["review_count"]
