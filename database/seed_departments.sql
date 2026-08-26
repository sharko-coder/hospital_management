USE hospital_management;

INSERT INTO departments (name, description) VALUES
('Cardiology', 'Diagnosis and treatment of heart and blood vessel conditions.'),
('Oncology', 'Diagnosis and treatment of cancer.'),
('Neurology', 'Diagnosis and treatment of brain, spine, and nervous system disorders.'),
('Orthopedics', 'Treatment of bones, joints, ligaments, and muscles.'),
('Dermatology', 'Diagnosis and treatment of skin, hair, and nail conditions.'),
('General Medicine', 'General health checkups and treatment of common illnesses.');

-- Note: Doctors and patients are NOT seeded here because their passwords
-- must be hashed the same way the app hashes them at registration.
-- We'll add a separate script on Day 2 (seed_demo_users.py) that creates
-- a few demo doctors/patients using the app's own registration logic,
-- so login credentials work correctly out of the box.
