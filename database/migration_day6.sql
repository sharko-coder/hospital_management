-- =========================================================
-- Migration: Day 6 advanced features
-- Run this AFTER schema.sql + seed_departments.sql
-- =========================================================
USE hospital_management;

-- ---------------------------------------------------------
-- Structured doctor availability (replaces free-text slots
-- for booking logic; old available_days/available_time columns
-- on `doctors` are kept for display but no longer drive booking)
-- ---------------------------------------------------------
CREATE TABLE doctor_availability (
    availability_id INT AUTO_INCREMENT PRIMARY KEY,
    doctor_id        INT NOT NULL,
    day_of_week      ENUM('Mon','Tue','Wed','Thu','Fri','Sat','Sun') NOT NULL,
    start_time       TIME NOT NULL,
    end_time         TIME NOT NULL,
    slot_minutes     INT NOT NULL DEFAULT 30,
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id) ON DELETE CASCADE
);

-- ---------------------------------------------------------
-- Doctor ratings & reviews (one per completed appointment)
-- ---------------------------------------------------------
CREATE TABLE reviews (
    review_id       INT AUTO_INCREMENT PRIMARY KEY,
    appointment_id  INT NOT NULL UNIQUE,
    doctor_id       INT NOT NULL,
    patient_id      INT NOT NULL,
    rating          TINYINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment         TEXT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (appointment_id) REFERENCES appointments(appointment_id) ON DELETE CASCADE,
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id) ON DELETE CASCADE,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE
);

-- ---------------------------------------------------------
-- Extra patient profile fields
-- ---------------------------------------------------------
ALTER TABLE patients
    ADD COLUMN emergency_contact_name VARCHAR(100) NULL,
    ADD COLUMN emergency_contact_phone VARCHAR(20) NULL;

-- ---------------------------------------------------------
-- Admin accounts (seeded via app/seed_admin.py, not public registration)
-- ---------------------------------------------------------
CREATE TABLE admins (
    admin_id        INT AUTO_INCREMENT PRIMARY KEY,
    name            VARCHAR(100) NOT NULL,
    email           VARCHAR(150) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_availability_doctor ON doctor_availability(doctor_id);
CREATE INDEX idx_reviews_doctor ON reviews(doctor_id);
