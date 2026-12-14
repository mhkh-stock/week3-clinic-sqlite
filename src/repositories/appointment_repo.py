"""Parameterized SQL for appointments: scheduling, conflict checks, JOINs,
and GROUP BY analytics. Every query uses ? placeholders only.
"""

import sqlite3


def book_appointment(
    conn: sqlite3.Connection,
    patient_id: int,
    doctor_id: int,
    appointment_date: str,
    time_slot: str,
) -> int:
    cursor = conn.execute(
        "INSERT INTO appointments "
        "(patient_id, doctor_id, appointment_date, time_slot, status) "
        "VALUES (?, ?, ?, ?, 'BOOKED')",
        (patient_id, doctor_id, appointment_date, time_slot),
    )
    return cursor.lastrowid


def find_conflict(
    conn: sqlite3.Connection,
    doctor_id: int,
    appointment_date: str,
    time_slot: str,
    exclude_appointment_id: int | None = None,
) -> dict | None:
    """Return an existing BOOKED appointment clashing with the given slot."""
    row = conn.execute(
        "SELECT id, patient_id, doctor_id, appointment_date, time_slot, status "
        "FROM appointments "
        "WHERE doctor_id = ? AND appointment_date = ? AND time_slot = ? "
        "AND status = 'BOOKED' AND id != ?",
        (doctor_id, appointment_date, time_slot, exclude_appointment_id or -1),
    ).fetchone()
    return dict(row) if row else None


def get_appointment(conn: sqlite3.Connection, appointment_id: int) -> dict | None:
    row = conn.execute(
        "SELECT id, patient_id, doctor_id, appointment_date, time_slot, status "
        "FROM appointments WHERE id = ?",
        (appointment_id,),
    ).fetchone()
    return dict(row) if row else None


def reschedule_appointment(
    conn: sqlite3.Connection,
    appointment_id: int,
    new_date: str,
    new_time_slot: str,
) -> None:
    conn.execute(
        "UPDATE appointments SET appointment_date = ?, time_slot = ? WHERE id = ?",
        (new_date, new_time_slot, appointment_id),
    )


def set_status(conn: sqlite3.Connection, appointment_id: int, status: str) -> None:
    conn.execute(
        "UPDATE appointments SET status = ? WHERE id = ?",
        (status, appointment_id),
    )


def patient_history(conn: sqlite3.Connection, patient_id: int) -> list[dict]:
    """Full visit history for one patient (INNER JOIN with doctors)."""
    rows = conn.execute(
        "SELECT a.id AS appointment_id, a.appointment_date, a.time_slot, "
        "a.status, d.full_name AS doctor_name, d.specialty "
        "FROM appointments a "
        "INNER JOIN doctors d ON d.id = a.doctor_id "
        "WHERE a.patient_id = ? "
        "ORDER BY a.appointment_date, a.time_slot",
        (patient_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def doctor_schedule(
    conn: sqlite3.Connection, doctor_id: int, appointment_date: str
) -> list[dict]:
    """One doctor's schedule for a day (INNER JOIN with patients)."""
    rows = conn.execute(
        "SELECT a.id AS appointment_id, a.time_slot, a.status, "
        "p.full_name AS patient_name, p.phone AS patient_phone "
        "FROM appointments a "
        "INNER JOIN patients p ON p.id = a.patient_id "
        "WHERE a.doctor_id = ? AND a.appointment_date = ? "
        "ORDER BY a.time_slot",
        (doctor_id, appointment_date),
    ).fetchall()
    return [dict(row) for row in rows]


def appointments_per_doctor(conn: sqlite3.Connection) -> list[dict]:
    """Workload report: appointment counts grouped by doctor and status."""
    rows = conn.execute(
        "SELECT d.full_name AS doctor_name, d.specialty, a.status, "
        "COUNT(*) AS total "
        "FROM appointments a "
        "INNER JOIN doctors d ON d.id = a.doctor_id "
        "GROUP BY d.id, a.status "
        "ORDER BY d.full_name, a.status"
    ).fetchall()
    return [dict(row) for row in rows]


def status_counts(conn: sqlite3.Connection) -> list[dict]:
    """Completion vs. cancellation summary across the whole clinic."""
    rows = conn.execute(
        "SELECT status, COUNT(*) AS total FROM appointments GROUP BY status"
    ).fetchall()
    return [dict(row) for row in rows]
