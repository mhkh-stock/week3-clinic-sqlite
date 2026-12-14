-- Clinic Appointment & Patient Records System
-- Normalized 3NF schema: patients, doctors, appointments.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS patients (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name  TEXT NOT NULL,
    phone      TEXT NOT NULL UNIQUE,
    age        INTEGER CHECK (age > 0 AND age < 130),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS doctors (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name  TEXT NOT NULL,
    specialty  TEXT NOT NULL,
    license_no TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS appointments (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id       INTEGER NOT NULL,
    doctor_id        INTEGER NOT NULL,
    appointment_date TEXT NOT NULL,  -- YYYY-MM-DD
    time_slot        TEXT NOT NULL,  -- HH:MM (24-hour)
    status           TEXT NOT NULL DEFAULT 'BOOKED'
                     CHECK (status IN ('BOOKED', 'COMPLETED', 'CANCELLED')),
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE RESTRICT,
    FOREIGN KEY (doctor_id)  REFERENCES doctors(id)  ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_appt_doctor_date
    ON appointments (doctor_id, appointment_date);
