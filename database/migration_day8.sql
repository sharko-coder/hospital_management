-- =========================================================
-- Migration: Day 8 — rooms, beds, and patient admissions
-- Run this AFTER migration_day7.sql
-- =========================================================
USE hospital_management;

-- ---------------------------------------------------------
-- Rooms (belong to a department)
-- ---------------------------------------------------------
CREATE TABLE rooms (
    room_id       INT AUTO_INCREMENT PRIMARY KEY,
    department_id INT NOT NULL,
    room_number   VARCHAR(20) NOT NULL,
    room_type     ENUM('General', 'Private', 'ICU', 'Emergency') NOT NULL DEFAULT 'General',
    FOREIGN KEY (department_id) REFERENCES departments(department_id) ON DELETE CASCADE,
    UNIQUE KEY unique_room (department_id, room_number)
);

-- ---------------------------------------------------------
-- Beds (belong to a room)
-- ---------------------------------------------------------
CREATE TABLE beds (
    bed_id      INT AUTO_INCREMENT PRIMARY KEY,
    room_id     INT NOT NULL,
    bed_number  VARCHAR(10) NOT NULL,
    FOREIGN KEY (room_id) REFERENCES rooms(room_id) ON DELETE CASCADE,
    UNIQUE KEY unique_bed (room_id, bed_number)
);

-- ---------------------------------------------------------
-- Admissions (a patient occupying a bed; discharge_date NULL = currently admitted)
-- ---------------------------------------------------------
CREATE TABLE admissions (
    admission_id    INT AUTO_INCREMENT PRIMARY KEY,
    patient_id      INT NOT NULL,
    bed_id          INT NOT NULL,
    doctor_id       INT NOT NULL,
    reason          VARCHAR(255),
    admission_date  DATE NOT NULL,
    discharge_date  DATE NULL,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE,
    FOREIGN KEY (bed_id) REFERENCES beds(bed_id) ON DELETE CASCADE,
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id) ON DELETE CASCADE
);

CREATE INDEX idx_admissions_bed ON admissions(bed_id);
CREATE INDEX idx_admissions_patient ON admissions(patient_id);

-- ---------------------------------------------------------
-- Seed a few rooms + beds per department so there's data to demo with
-- ---------------------------------------------------------
INSERT INTO rooms (department_id, room_number, room_type)
SELECT department_id, 'G-101', 'General' FROM departments
UNION ALL
SELECT department_id, 'G-102', 'General' FROM departments
UNION ALL
SELECT department_id, 'ICU-1', 'ICU' FROM departments;

INSERT INTO beds (room_id, bed_number)
SELECT room_id, 'A' FROM rooms
UNION ALL
SELECT room_id, 'B' FROM rooms WHERE room_type != 'ICU';
