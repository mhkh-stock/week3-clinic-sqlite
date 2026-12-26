# Clinic Appointment & Patient Records System (SQLite)

**IT Simplera — Python Development Internship, Week 3 (Task 3 of 8)**
**Author: Muhammad Hashir** · Team Lead: Zafar Ullah

A database-driven Python application backed by SQLite that manages patient
registrations, doctor profiles, and appointment scheduling with automated
double-booking prevention, SQL JOIN reports, and aggregate analytics —
built in a clean 3-layer modular architecture.

## Problem

Local clinics relying on paper registers or flat files suffer from
double-booked doctor time slots, duplicate or inconsistent patient records,
and slow manual lookup of patient visit histories. This system solves all
three with a normalized relational database, unique constraints, foreign
keys, and conflict-checked scheduling.

## Features

- **Patient & doctor management** — register, update, search, and list
  records with unique phone-number and license-number validation
- **Appointment scheduling** — book, reschedule, complete, and cancel
  appointments; booking the same doctor at the same date and time slot is
  automatically rejected (double-booking prevention), and a cancelled slot
  becomes bookable again
- **Visit history & daily schedules** — SQL `INNER JOIN` queries show a
  patient's full history with doctor names/specialties, and each doctor's
  day schedule with patient names and phone numbers
- **Clinic analytics** — SQL `GROUP BY` aggregate reports: appointments per
  doctor by status, and overall completion vs. cancellation counts
- **SQL-injection safe** — 100% parameterized queries (`?` placeholders);
  zero string interpolation in SQL anywhere in the codebase
- **Referential integrity** — `PRAGMA foreign_keys = ON` on every
  connection; orphan appointments and deleting a patient/doctor who has
  appointment records are blocked by the database itself
- **Transaction safety** — context managers commit on success and roll back
  automatically on exceptions
- **Formatted CLI** — interactive menu with `tabulate` grid tables, plus a
  one-command `--demo` mode for presentations

## Tech Stack

Python 3.11+ · SQLite 3 (`sqlite3` standard library) · tabulate · pytest ·
Git & GitHub

## Database Design (3NF)

Three normalized tables with primary keys, unique constraints, foreign
keys (`ON DELETE RESTRICT`), check constraints, and a query index.
Full DDL: [`src/db/schema.sql`](src/db/schema.sql).

```
patients                          doctors
┌──────────────────────┐          ┌──────────────────────┐
│ id          PK       │          │ id          PK       │
│ full_name   NOT NULL │          │ full_name   NOT NULL │
│ phone       UNIQUE   │          │ specialty   NOT NULL │
│ age         CHECK    │          │ license_no  UNIQUE   │
│ created_at  DEFAULT  │          └──────────┬───────────┘
└──────────┬───────────┘                     │ 1
           │ 1                               │
           │        appointments             │
           │     ┌──────────────────────┐    │
           └────<│ id          PK       │>───┘
                 │ patient_id  FK       │
                 │ doctor_id   FK       │
                 │ appointment_date     │
                 │ time_slot            │
                 │ status  BOOKED /     │
                 │   COMPLETED /        │
                 │   CANCELLED          │
                 └──────────────────────┘
        Index: idx_appt_doctor_date (doctor_id, appointment_date)
```

One patient has many appointments; one doctor has many appointments. The
appointments table is the junction that connects them, so no patient or
doctor data is ever duplicated.

## Project Structure

```
week3-clinic-system/
├── src/
│   ├── db/
│   │   ├── connection.py        # Connection + context manager, FK pragma ON
│   │   └── schema.sql           # Normalized 3NF DDL + index
│   ├── repositories/
│   │   ├── patient_repo.py      # Parameterized SQL CRUD for patients
│   │   ├── doctor_repo.py       # Parameterized SQL CRUD for doctors
│   │   └── appointment_repo.py  # Scheduling, conflict check, JOIN reports
│   ├── services/
│   │   └── clinic_service.py    # Validation & double-booking rules
│   └── main.py                  # Interactive CLI menu + tabulate output
├── tests/
│   └── test_clinic_db.py        # 27 pytest tests on in-memory SQLite
├── screenshots/                 # Terminal & test screenshots
├── .gitignore                   # Excludes venv/, .env, *.db
├── requirements.txt
└── README.md
```

Architecture (3 layers): CLI (`main.py`) → Service (`clinic_service.py`,
business rules) → Repository & DB (`repositories/`, `db/`, SQL only).

## Setup & Usage

```bash
# 1. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the interactive CLI (creates clinic.db automatically)
python -m src.main

# Or run the guided demo (sample data, in-memory, safe to repeat)
python -m src.main --demo
```

CLI menu:

```
 1. Register patient          8. Complete appointment
 2. List patients             9. Cancel appointment
 3. Search patients          10. Patient visit history
 4. Register doctor          11. Doctor daily schedule
 5. List doctors             12. Clinic analytics report
 6. Book appointment          0. Exit
 7. Reschedule appointment
```

Input rules: dates as `YYYY-MM-DD`, time slots as 24-hour `HH:MM`
(e.g. `10:30`), phone numbers with digits/spaces/`-` and an optional
leading `+`. Invalid input is rejected with a clear message — the app
never crashes on bad input.

## Testing

The pytest suite runs against isolated in-memory SQLite databases
(`:memory:`), verifying CRUD, unique constraints, foreign-key enforcement,
double-booking rejection, reschedule conflicts, status rules, transaction
rollback, JOIN reports, and analytics counts.

```bash
pytest -v
```

## Notes

- `clinic.db` is created locally at runtime and is git-ignored (`*.db`),
  along with `venv/` and `.env`.
- Appointment conflict rule: a doctor cannot hold two `BOOKED`
  appointments on the same date at the same time slot. Completed and
  cancelled appointments do not block a slot.


## License

All rights reserved. This repository is public for viewing only — see
`LICENSE`.
