"""
beds.py — room, bed, and admission logic shared by both the patient
and doctor portals. A bed is "occupied" if it has an admission row
with discharge_date IS NULL; there's no separate status column to
keep occupancy always in sync with the actual admission records.
"""

from datetime import date
from db import run_query


def get_capacity_summary():
    """Per-department bed counts: total, occupied, available."""
    query = """
        SELECT dept.name AS department_name,
               COUNT(b.bed_id) AS total_beds,
               SUM(CASE WHEN a.admission_id IS NOT NULL THEN 1 ELSE 0 END) AS occupied_beds
        FROM departments dept
        JOIN rooms r ON r.department_id = dept.department_id
        JOIN beds b ON b.room_id = r.room_id
        LEFT JOIN admissions a ON a.bed_id = b.bed_id AND a.discharge_date IS NULL
        GROUP BY dept.department_id, dept.name
        ORDER BY dept.name
    """
    rows = run_query(query, fetch=True) or []
    for r in rows:
        r["available_beds"] = r["total_beds"] - r["occupied_beds"]
    return rows


def get_available_beds(department_id=None):
    """Beds with no active admission, optionally filtered to one department."""
    query = """
        SELECT b.bed_id, b.bed_number, r.room_number, r.room_type, dept.name AS department_name
        FROM beds b
        JOIN rooms r ON b.room_id = r.room_id
        JOIN departments dept ON r.department_id = dept.department_id
        LEFT JOIN admissions a ON a.bed_id = b.bed_id AND a.discharge_date IS NULL
        WHERE a.admission_id IS NULL
    """
    params = ()
    if department_id:
        query += " AND dept.department_id = %s"
        params = (department_id,)
    query += " ORDER BY dept.name, r.room_number, b.bed_number"

    return run_query(query, params, fetch=True) or []


def admit_patient(patient_id, bed_id, doctor_id, reason):
    # Guard against double-booking a bed between page load and submit
    taken = run_query(
        "SELECT 1 FROM admissions WHERE bed_id = %s AND discharge_date IS NULL",
        (bed_id,), fetch_one=True
    )
    if taken:
        return False, "That bed was just taken. Please pick another."

    query = """
        INSERT INTO admissions (patient_id, bed_id, doctor_id, reason, admission_date)
        VALUES (%s, %s, %s, %s, %s)
    """
    new_id = run_query(query, (patient_id, bed_id, doctor_id, reason, date.today()))
    if new_id is None:
        return False, "Something went wrong. Please try again."
    return True, new_id


def discharge_patient(admission_id, doctor_id):
    query = """
        UPDATE admissions
        SET discharge_date = %s
        WHERE admission_id = %s AND doctor_id = %s AND discharge_date IS NULL
    """
    run_query(query, (date.today(), admission_id, doctor_id))


def get_doctor_current_admissions(doctor_id):
    query = """
        SELECT a.admission_id, a.reason, a.admission_date,
               p.name AS patient_name, r.room_number, r.room_type, b.bed_number
        FROM admissions a
        JOIN patients p ON a.patient_id = p.patient_id
        JOIN beds b ON a.bed_id = b.bed_id
        JOIN rooms r ON b.room_id = r.room_id
        WHERE a.doctor_id = %s AND a.discharge_date IS NULL
        ORDER BY a.admission_date DESC
    """
    return run_query(query, (doctor_id,), fetch=True) or []


def get_patient_current_admission(patient_id):
    query = """
        SELECT a.admission_id, a.reason, a.admission_date,
               r.room_number, r.room_type, b.bed_number,
               doc.name AS doctor_name
        FROM admissions a
        JOIN beds b ON a.bed_id = b.bed_id
        JOIN rooms r ON b.room_id = r.room_id
        JOIN doctors doc ON a.doctor_id = doc.doctor_id
        WHERE a.patient_id = %s AND a.discharge_date IS NULL
        LIMIT 1
    """
    return run_query(query, (patient_id,), fetch_one=True)
