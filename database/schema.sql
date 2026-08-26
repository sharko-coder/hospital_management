-- =========================================================
-- Hospital Management System - Database Schema
-- Database: MySQL
-- =========================================================

CREATE DATABASE IF NOT EXISTS hospital_management;
USE hospital_management;

-- ---------------------------------------------------------
-- 1. DEPARTMENTS
-- ---------------------------------------------------------
CREATE TABLE departments (
    department_id   INT AUTO_INCREMENT PRIMARY KEY,
    name            VARCHAR(100) NOT NULL UNIQUE,
    description     TEXT
);

-- ---------------------------------------------------------
-- 2. DOCTORS
-- ---------------------------------------------------------
CREATE TABLE doctors (
    doctor_id       INT AUTO_INCREMENT PRIMARY KEY,
    name            VARCHAR(100) NOT NULL,
    email           VARCHAR(150) NOT NULL UNIQUE,
    phone           VARCHAR(20) NOT NULL,
    password_hash   VARCHAR(255) NOT NULL,
    department_id   INT NOT NULL,
    specialization  VARCHAR(150),
    experience_years INT DEFAULT 0,
    available_days  VARCHAR(100),      -- e.g. 'Mon,Wed,Fri'
    available_time  VARCHAR(100),      -- e.g. '10:00-14:00'
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (department_id) REFERENCES departments(department_id)
        ON DELETE RESTRICT ON UPDATE CASCADE
);

-- ---------------------------------------------------------
-- 3. PATIENTS
-- ---------------------------------------------------------
CREATE TABLE patients (
    patient_id      INT AUTO_INCREMENT PRIMARY KEY,
    name            VARCHAR(100) NOT NULL,
    email           VARCHAR(150) NOT NULL UNIQUE,
    phone           VARCHAR(20) NOT NULL,
    password_hash   VARCHAR(255) NOT NULL,
    dob             DATE,
    gender          ENUM('Male','Female','Other'),
    address         TEXT,
    blood_group     VARCHAR(5),
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ---------------------------------------------------------
-- 4. APPOINTMENTS
-- ---------------------------------------------------------
CREATE TABLE appointments (
    appointment_id  INT AUTO_INCREMENT PRIMARY KEY,
    patient_id      INT NOT NULL,
    doctor_id       INT NOT NULL,
    appointment_date DATE NOT NULL,
    appointment_time TIME NOT NULL,
    reason          VARCHAR(255),
    status          ENUM('Pending','Confirmed','Completed','Cancelled') DEFAULT 'Pending',
    urgency         ENUM('Low','Medium','High') DEFAULT 'Low',
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE,
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id) ON DELETE CASCADE,
    UNIQUE KEY unique_slot (doctor_id, appointment_date, appointment_time)
);

-- ---------------------------------------------------------
-- 5. MEDICAL HISTORY
-- ---------------------------------------------------------
CREATE TABLE medical_history (
    history_id      INT AUTO_INCREMENT PRIMARY KEY,
    patient_id      INT NOT NULL,
    condition_name  VARCHAR(150) NOT NULL,
    diagnosis_date  DATE,
    notes           TEXT,
    added_by_doctor_id INT NULL,       -- NULL if patient self-reported at registration
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE,
    FOREIGN KEY (added_by_doctor_id) REFERENCES doctors(doctor_id) ON DELETE SET NULL
);

-- ---------------------------------------------------------
-- 6. PRESCRIPTIONS
-- ---------------------------------------------------------
CREATE TABLE prescriptions (
    prescription_id INT AUTO_INCREMENT PRIMARY KEY,
    appointment_id  INT NOT NULL,
    doctor_id       INT NOT NULL,
    patient_id      INT NOT NULL,
    file_path       VARCHAR(500),      -- path to uploaded PDF/image
    medicines       TEXT,              -- optional: typed-out medicine list
    notes           TEXT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (appointment_id) REFERENCES appointments(appointment_id) ON DELETE CASCADE,
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id) ON DELETE CASCADE,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE
);

-- ---------------------------------------------------------
-- 7. REPORTS (lab reports, scans, etc.)
-- ---------------------------------------------------------
CREATE TABLE reports (
    report_id       INT AUTO_INCREMENT PRIMARY KEY,
    appointment_id  INT NOT NULL,
    doctor_id       INT NOT NULL,
    patient_id      INT NOT NULL,
    report_type     VARCHAR(100),      -- e.g. 'Blood Test', 'X-Ray'
    file_path       VARCHAR(500) NOT NULL,
    uploaded_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (appointment_id) REFERENCES appointments(appointment_id) ON DELETE CASCADE,
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id) ON DELETE CASCADE,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE
);

-- ---------------------------------------------------------
-- Helpful indexes for common lookups
-- ---------------------------------------------------------
CREATE INDEX idx_appt_patient ON appointments(patient_id);
CREATE INDEX idx_appt_doctor ON appointments(doctor_id);
CREATE INDEX idx_doctor_dept ON doctors(department_id);
CREATE INDEX idx_history_patient ON medical_history(patient_id);
