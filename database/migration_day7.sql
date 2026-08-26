-- =========================================================
-- Migration: Day 7 — doctor bio field
-- Run this AFTER migration_day6.sql
-- =========================================================
USE hospital_management;

ALTER TABLE doctors
    ADD COLUMN bio TEXT NULL;
