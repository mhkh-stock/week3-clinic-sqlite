"""Parameterized SQL CRUD operations for the doctors table.

Every query uses ? placeholders — no string interpolation in SQL anywhere,
which prevents SQL injection.
"""

import sqlite3


def _like_pattern(keyword: str) -> str:
    """Escape LIKE wildcards so % and _ in a search match literally."""
    escaped = keyword.replace("\\", "\\\\").replace("%", "\\%") \
        .replace("_", "\\_")
    return f"%{escaped}%"


def add_doctor(
    conn: sqlite3.Connection, full_name: str, specialty: str, license_no: str
) -> int:
    cursor = conn.execute(
        "INSERT INTO doctors (full_name, specialty, license_no) VALUES (?, ?, ?)",
        (full_name, specialty, license_no),
    )
    return cursor.lastrowid


def get_doctor(conn: sqlite3.Connection, doctor_id: int) -> dict | None:
    row = conn.execute(
        "SELECT id, full_name, specialty, license_no FROM doctors WHERE id = ?",
        (doctor_id,),
    ).fetchone()
    return dict(row) if row else None


def get_doctor_by_license(conn: sqlite3.Connection, license_no: str) -> dict | None:
    row = conn.execute(
        "SELECT id, full_name, specialty, license_no FROM doctors "
        "WHERE license_no = ?",
        (license_no,),
    ).fetchone()
    return dict(row) if row else None


def update_doctor(
    conn: sqlite3.Connection,
    doctor_id: int,
    full_name: str | None = None,
    specialty: str | None = None,
    license_no: str | None = None,
) -> None:
    current = get_doctor(conn, doctor_id)
    if current is None:
        return
    conn.execute(
        "UPDATE doctors SET full_name = ?, specialty = ?, license_no = ? "
        "WHERE id = ?",
        (
            full_name if full_name is not None else current["full_name"],
            specialty if specialty is not None else current["specialty"],
            license_no if license_no is not None else current["license_no"],
            doctor_id,
        ),
    )


def search_doctors(conn: sqlite3.Connection, keyword: str) -> list[dict]:
    rows = conn.execute(
        "SELECT id, full_name, specialty, license_no FROM doctors "
        "WHERE full_name LIKE ? ESCAPE '\\' OR specialty LIKE ? ESCAPE '\\' ORDER BY full_name",
        (_like_pattern(keyword), _like_pattern(keyword)),
    ).fetchall()
    return [dict(row) for row in rows]


def list_doctors(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        "SELECT id, full_name, specialty, license_no FROM doctors ORDER BY id"
    ).fetchall()
    return [dict(row) for row in rows]


def delete_doctor(conn: sqlite3.Connection, doctor_id: int) -> None:
    # ON DELETE RESTRICT blocks this if the doctor has appointments.
    conn.execute("DELETE FROM doctors WHERE id = ?", (doctor_id,))
