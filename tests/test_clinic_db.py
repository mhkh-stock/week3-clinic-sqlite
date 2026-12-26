"""Pytest suite for the Clinic Appointment & Patient Records System.

Every test runs against an isolated in-memory SQLite database
(sqlite3.connect(':memory:') via get_connection), verifying CRUD,
foreign-key enforcement, and double-booking rejection.
"""

import sqlite3

import pytest

from src.db.connection import db_session, get_connection, init_db
from src.repositories import appointment_repo
from src.services.clinic_service import ClinicError, ClinicService


@pytest.fixture()
def service():
    conn = get_connection(":memory:")
    init_db(conn)
    yield ClinicService(conn)
    conn.close()


@pytest.fixture()
def seeded(service):
    """Two doctors and two patients ready for booking tests."""
    ids = {
        "dr_ahmed": service.register_doctor("Dr. Ahmed Khan", "Cardiology", "LIC-1001"),
        "dr_sana": service.register_doctor("Dr. Sana Tariq", "Pediatrics", "LIC-1002"),
        "ali": service.register_patient("Ali Raza", "+92 300 1234567", 34),
        "fatima": service.register_patient("Fatima Noor", "+92 321 7654321", 28),
    }
    return ids


# --------------------------------------------------------------- patients ---

def test_register_and_list_patient(service):
    patient_id = service.register_patient("Ali Raza", "+92 300 1234567", 34)
    patients = service.list_patients()
    assert len(patients) == 1
    assert patients[0]["id"] == patient_id
    assert patients[0]["full_name"] == "Ali Raza"


def test_duplicate_patient_phone_rejected(service):
    service.register_patient("Ali Raza", "+92 300 1234567", 34)
    with pytest.raises(ClinicError, match="already registered"):
        service.register_patient("Ali Clone", "+92 300 1234567", 40)


def test_invalid_phone_rejected(service):
    with pytest.raises(ClinicError, match="Invalid phone"):
        service.register_patient("Ali Raza", "not-a-phone", 34)


def test_invalid_age_rejected(service):
    with pytest.raises(ClinicError, match="Age"):
        service.register_patient("Ali Raza", "+92 300 1234567", 0)
    with pytest.raises(ClinicError, match="Age"):
        service.register_patient("Ali Raza", "+92 300 1234567", 200)


def test_update_patient(service):
    patient_id = service.register_patient("Ali Raza", "+92 300 1234567", 34)
    updated = service.update_patient(patient_id, age=35, phone="+92 300 9999999")
    assert updated["age"] == 35
    assert updated["phone"] == "+92 300 9999999"


def test_search_patients(service):
    service.register_patient("Ali Raza", "+92 300 1234567", 34)
    service.register_patient("Fatima Noor", "+92 321 7654321", 28)
    results = service.search_patients("fatima")
    assert len(results) == 1
    assert results[0]["full_name"] == "Fatima Noor"


# ---------------------------------------------------------------- doctors ---

def test_register_doctor_and_duplicate_license_rejected(service):
    service.register_doctor("Dr. Ahmed Khan", "Cardiology", "LIC-1001")
    with pytest.raises(ClinicError, match="already registered"):
        service.register_doctor("Dr. Other", "Neurology", "LIC-1001")


def test_search_doctors_by_specialty(service, seeded):
    results = service.search_doctors("Cardiology")
    assert len(results) == 1
    assert results[0]["full_name"] == "Dr. Ahmed Khan"


# ----------------------------------------------------------- appointments ---

def test_book_appointment_success(service, seeded):
    appointment_id = service.book_appointment(
        seeded["ali"], seeded["dr_ahmed"], "2026-12-20", "10:00"
    )
    history = service.patient_history(seeded["ali"])
    assert history[0]["appointment_id"] == appointment_id
    assert history[0]["status"] == "BOOKED"


def test_double_booking_same_doctor_slot_rejected(service, seeded):
    service.book_appointment(seeded["ali"], seeded["dr_ahmed"], "2026-12-20", "10:00")
    with pytest.raises(ClinicError, match="Double booking prevented"):
        service.book_appointment(
            seeded["fatima"], seeded["dr_ahmed"], "2026-12-20", "10:00"
        )


def test_same_slot_different_doctor_allowed(service, seeded):
    service.book_appointment(seeded["ali"], seeded["dr_ahmed"], "2026-12-20", "10:00")
    appointment_id = service.book_appointment(
        seeded["fatima"], seeded["dr_sana"], "2026-12-20", "10:00"
    )
    assert appointment_id > 0


def test_cancelled_slot_can_be_rebooked(service, seeded):
    first = service.book_appointment(
        seeded["ali"], seeded["dr_ahmed"], "2026-12-20", "10:00"
    )
    service.cancel_appointment(first)
    rebooked = service.book_appointment(
        seeded["fatima"], seeded["dr_ahmed"], "2026-12-20", "10:00"
    )
    assert rebooked != first


def test_reschedule_to_free_slot(service, seeded):
    appointment_id = service.book_appointment(
        seeded["ali"], seeded["dr_ahmed"], "2026-12-20", "10:00"
    )
    updated = service.reschedule_appointment(appointment_id, "2026-12-21", "11:30")
    assert updated["appointment_date"] == "2026-12-21"
    assert updated["time_slot"] == "11:30"


def test_reschedule_into_conflict_rejected(service, seeded):
    service.book_appointment(seeded["ali"], seeded["dr_ahmed"], "2026-12-20", "10:00")
    second = service.book_appointment(
        seeded["fatima"], seeded["dr_ahmed"], "2026-12-20", "12:00"
    )
    with pytest.raises(ClinicError, match="Double booking prevented"):
        service.reschedule_appointment(second, "2026-12-20", "10:00")


def test_complete_and_cancel_status_rules(service, seeded):
    first = service.book_appointment(
        seeded["ali"], seeded["dr_ahmed"], "2026-12-20", "10:00"
    )
    assert service.complete_appointment(first)["status"] == "COMPLETED"
    with pytest.raises(ClinicError, match="already COMPLETED"):
        service.cancel_appointment(first)


def test_invalid_date_and_time_formats_rejected(service, seeded):
    with pytest.raises(ClinicError, match="Invalid date"):
        service.book_appointment(seeded["ali"], seeded["dr_ahmed"], "20-12-2026", "10:00")
    with pytest.raises(ClinicError, match="Invalid time"):
        service.book_appointment(seeded["ali"], seeded["dr_ahmed"], "2026-12-20", "25:99")


def test_booking_unknown_patient_or_doctor_rejected(service, seeded):
    with pytest.raises(ClinicError, match="Patient #999"):
        service.book_appointment(999, seeded["dr_ahmed"], "2026-12-20", "10:00")
    with pytest.raises(ClinicError, match="Doctor #999"):
        service.book_appointment(seeded["ali"], 999, "2026-12-20", "10:00")


# ------------------------------------------------------- integrity rules ---

def test_foreign_keys_prevent_orphan_appointment(service, seeded):
    # Direct repository insert bypassing service checks: the database itself
    # must reject it because PRAGMA foreign_keys = ON.
    with pytest.raises(sqlite3.IntegrityError):
        with service.conn:
            appointment_repo.book_appointment(
                service.conn, 999, seeded["dr_ahmed"], "2026-12-20", "10:00"
            )


def test_delete_patient_with_appointments_blocked(service, seeded):
    service.book_appointment(seeded["ali"], seeded["dr_ahmed"], "2026-12-20", "10:00")
    with pytest.raises(ClinicError, match="Cannot delete"):
        service.delete_patient(seeded["ali"])


def test_transaction_rolls_back_on_error(tmp_path):
    db_path = tmp_path / "rollback.db"
    with pytest.raises(RuntimeError):
        with db_session(db_path) as conn:
            conn.execute(
                "INSERT INTO patients (full_name, phone, age) VALUES (?, ?, ?)",
                ("Ghost Patient", "+92 300 0000000", 30),
            )
            raise RuntimeError("simulated failure")
    with db_session(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
    assert count == 0


# ---------------------------------------------------------------- reports ---

def test_patient_history_join_shows_doctor_details(service, seeded):
    service.book_appointment(seeded["ali"], seeded["dr_ahmed"], "2026-12-20", "10:00")
    service.book_appointment(seeded["ali"], seeded["dr_sana"], "2026-12-21", "09:00")
    history = service.patient_history(seeded["ali"])
    assert len(history) == 2
    assert history[0]["doctor_name"] == "Dr. Ahmed Khan"
    assert history[0]["specialty"] == "Cardiology"
    assert history[1]["doctor_name"] == "Dr. Sana Tariq"


def test_doctor_schedule_join_shows_patient_details(service, seeded):
    service.book_appointment(seeded["ali"], seeded["dr_ahmed"], "2026-12-20", "10:00")
    service.book_appointment(seeded["fatima"], seeded["dr_ahmed"], "2026-12-20", "11:00")
    service.book_appointment(seeded["ali"], seeded["dr_ahmed"], "2026-12-21", "10:00")
    schedule = service.doctor_schedule(seeded["dr_ahmed"], "2026-12-20")
    assert [row["patient_name"] for row in schedule] == ["Ali Raza", "Fatima Noor"]


def test_clinic_analytics_counts(service, seeded):
    first = service.book_appointment(
        seeded["ali"], seeded["dr_ahmed"], "2026-12-20", "10:00"
    )
    second = service.book_appointment(
        seeded["fatima"], seeded["dr_ahmed"], "2026-12-20", "11:00"
    )
    service.book_appointment(seeded["ali"], seeded["dr_sana"], "2026-12-20", "10:00")
    service.complete_appointment(first)
    service.cancel_appointment(second)

    analytics = service.clinic_analytics()
    status = {row["status"]: row["total"] for row in analytics["status_counts"]}
    assert status == {"BOOKED": 1, "COMPLETED": 1, "CANCELLED": 1}

    per_doctor = {
        (row["doctor_name"], row["status"]): row["total"]
        for row in analytics["appointments_per_doctor"]
    }
    assert per_doctor[("Dr. Ahmed Khan", "COMPLETED")] == 1
    assert per_doctor[("Dr. Ahmed Khan", "CANCELLED")] == 1
    assert per_doctor[("Dr. Sana Tariq", "BOOKED")] == 1


def test_register_patient_rejects_non_text_name_and_bool_age(service):
    with pytest.raises(ClinicError):
        service.register_patient(123, "+92 300 1234567", 30)
    with pytest.raises(ClinicError):
        service.register_patient("Ali", "+92 300 1234567", True)


def test_search_treats_like_wildcards_literally(service):
    service.register_patient("Ali Raza", "+92 300 1234567", 34)
    assert service.search_patients("%") == []
    assert service.search_patients("_") == []
    with pytest.raises(ClinicError):
        service.search_patients(None)
    with pytest.raises(ClinicError):
        service.search_patients("   ")


def test_update_rejects_unknown_fields(service):
    pid = service.register_patient("Ali Raza", "+92 300 1234567", 34)
    with pytest.raises(ClinicError):
        service.update_patient(pid, nickname="Al")
    did = service.register_doctor("Dr. Sana", "Pediatrics", "LIC-9")
    with pytest.raises(ClinicError):
        service.update_doctor(did, room="4")


def test_doctor_schedule_rejects_non_canonical_date(service):
    did = service.register_doctor("Dr. Sana", "Pediatrics", "LIC-9")
    with pytest.raises(ClinicError):
        service.doctor_schedule(did, "2026-2-3")
