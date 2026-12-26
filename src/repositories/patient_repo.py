"""Parameterized SQL CRUD operations for the patients table.

Every query uses ? placeholders — no string interpolation in SQL anywhere,
which prevents SQL injection.
"""

import sqlite3


def _like_pattern(keyword: str) -> str:
    """Escape LIKE wildcards so % and _ in a search match literally."""
    escaped = keyword.replace("\\", "\\\\").replace("%", "\\%") \
        .replace("_", "\\_")
    return f"%{escaped}%"


def add_patient(conn: sqlite3.Connection, full_name: str, phone: str, age: int) -> int:
    cursor = conn.execute(
        "INSERT INTO patients (full_name, phone, age) VALUES (?, ?, ?)",
        (full_name, phone, age),
    )
    return cursor.lastrowid


def get_patient(conn: sqlite3.Connection, patient_id: int) -> dict | None:
    row = conn.execute(
        "SELECT id, full_name, phone, age, created_at FROM patients WHERE id = ?",
        (patient_id,),
    ).fetchone()
    return dict(row) if row else None


def get_patient_by_phone(conn: sqlite3.Connection, phone: str) -> dict | None:
    row = conn.execute(
        "SELECT id, full_name, phone, age, created_at FROM patients WHERE phone = ?",
        (phone,),
    ).fetchone()
    return dict(row) if row else None


def update_patient(
    conn: sqlite3.Connection,
    patient_id: int,
    full_name: str | None = None,
    phone: str | None = None,
    age: int | None = None,
) -> None:
    current = get_patient(conn, patient_id)
    if current is None:
        return
    conn.execute(
        "UPDATE patients SET full_name = ?, phone = ?, age = ? WHERE id = ?",
        (
            full_name if full_name is not None else current["full_name"],
            phone if phone is not None else current["phone"],
            age if age is not None else current["age"],
            patient_id,
        ),
    )


def search_patients(conn: sqlite3.Connection, keyword: str) -> list[dict]:
    rows = conn.execute(
        "SELECT id, full_name, phone, age, created_at FROM patients "
        "WHERE full_name LIKE ? ESCAPE '\\' OR phone LIKE ? ESCAPE '\\' ORDER BY full_name",
        (_like_pattern(keyword), _like_pattern(keyword)),
    ).fetchall()
    return [dict(row) for row in rows]


def list_patients(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        "SELECT id, full_name, phone, age, created_at FROM patients ORDER BY id"
    ).fetchall()
    return [dict(row) for row in rows]


def delete_patient(conn: sqlite3.Connection, patient_id: int) -> None:
    # ON DELETE RESTRICT blocks this if the patient has appointments.
    conn.execute("DELETE FROM patients WHERE id = ?", (patient_id,))
