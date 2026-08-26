"""
auth.py — registration and login logic for both patients and doctors.
Passwords are always hashed with bcrypt before touching the database;
we never store or compare plain-text passwords.
"""

import bcrypt
from db import run_query


# ---------------------------------------------------------------------
# Password helpers
# ---------------------------------------------------------------------

def hash_password(plain_password: str) -> str:
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


# ---------------------------------------------------------------------
# Patient registration / login
# ---------------------------------------------------------------------

def email_exists(table: str, email: str) -> bool:
    query = f"SELECT 1 FROM {table} WHERE email = %s"
    row = run_query(query, (email,), fetch_one=True)
    return row is not None


def register_patient(name, email, phone, password, dob, gender, address, blood_group):
    if email_exists("patients", email):
        return False, "An account with this email already exists."

    query = """
        INSERT INTO patients (name, email, phone, password_hash, dob, gender, address, blood_group)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """
    params = (name, email, phone, hash_password(password), dob, gender, address, blood_group)
    new_id = run_query(query, params)

    if new_id is None:
        return False, "Something went wrong while creating your account. Please try again."
    return True, new_id


def login_patient(email, password):
    query = "SELECT * FROM patients WHERE email = %s"
    patient = run_query(query, (email,), fetch_one=True)

    if patient is None:
        return False, "No account found with that email."
    if not verify_password(password, patient["password_hash"]):
        return False, "Incorrect password."
    return True, patient


# ---------------------------------------------------------------------
# Doctor registration / login
# ---------------------------------------------------------------------

def register_doctor(name, email, phone, password, department_id, specialization,
                     experience_years, available_days, available_time):
    if email_exists("doctors", email):
        return False, "An account with this email already exists."

    query = """
        INSERT INTO doctors (name, email, phone, password_hash, department_id,
                              specialization, experience_years, available_days, available_time)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    params = (name, email, phone, hash_password(password), department_id,
              specialization, experience_years, available_days, available_time)
    new_id = run_query(query, params)

    if new_id is None:
        return False, "Something went wrong while creating your account. Please try again."
    return True, new_id


def login_doctor(email, password):
    query = "SELECT * FROM doctors WHERE email = %s"
    doctor = run_query(query, (email,), fetch_one=True)

    if doctor is None:
        return False, "No account found with that email."
    if not verify_password(password, doctor["password_hash"]):
        return False, "Incorrect password."
    return True, doctor


# ---------------------------------------------------------------------
# Departments (used to populate the doctor registration dropdown)
# ---------------------------------------------------------------------

def get_all_departments():
    query = "SELECT department_id, name FROM departments ORDER BY name"
    return run_query(query, fetch=True) or []
