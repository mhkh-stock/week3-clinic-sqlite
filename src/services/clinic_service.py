"""Service layer: business validation and appointment conflict rules.

The CLI talks only to this layer; this layer talks to the repositories.
All writes run inside `with self.conn:` blocks, so each operation commits
atomically on success and rolls back automatically on any exception.
"""

import re
import sqlite3
from datetime import datetime

from src.repositories import appointment_repo, doctor_repo, patient_repo

PHONE_PATTERN = re.compile(r"^\+?[0-9][0-9\s\-]{6,14}$")
TIME_PATTERN = re.compile(r"^([01][0-9]|2[0-3]):[0-5][0-9]$")


class ClinicError(ValueError):
    """Raised when a business rule or validation check fails."""


class ClinicService:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    # ---------------------------------------------------------- validation
    @staticmethod
    def _require_text(value: str, field: str) -> str:
        if not isinstance(value, str):
            raise ClinicError(f"{field} must be text.")
        value = value.strip()
        if not value:
            raise ClinicError(f"{field} must not be empty.")
        return value

    @classmethod
    def _validate_phone(cls, phone: str) -> str:
        phone = cls._require_text(phone, "Phone number")
        if not PHONE_PATTERN.match(phone):
            raise ClinicError(
                "Invalid phone number. Use digits, spaces, '-' and an "
                "optional leading '+', e.g. +92 300 1234567."
            )
        return phone

    @staticmethod
    def _validate_age(age: int) -> int:
        if isinstance(age, bool) or not isinstance(age, int) \
                or not (0 < age < 130):
            raise ClinicError("Age must be a whole number between 1 and 129.")
        return age

    @staticmethod
    def _validate_date(appointment_date: str) -> str:
        # Strict shape first: strptime alone accepts "2026-2-3", which
        # would be stored non-canonically and break date comparisons.
        if not isinstance(appointment_date, str) or not re.match(
                r"^\d{4}-\d{2}-\d{2}$", appointment_date):
            raise ClinicError("Invalid date. Use YYYY-MM-DD, e.g. 2026-12-20.")
        try:
            datetime.strptime(appointment_date, "%Y-%m-%d")
        except ValueError:
            raise ClinicError("Invalid date. Use YYYY-MM-DD, e.g. 2026-12-20.")
        return appointment_date

    @staticmethod
    def _validate_time_slot(time_slot: str) -> str:
        if not TIME_PATTERN.match(time_slot or ""):
            raise ClinicError("Invalid time slot. Use 24-hour HH:MM, e.g. 10:30.")
        return time_slot

    # ------------------------------------------------------------ patients
    def register_patient(self, full_name: str, phone: str, age: int) -> int:
        full_name = self._require_text(full_name, "Patient name")
        phone = self._validate_phone(phone)
        age = self._validate_age(age)
        if patient_repo.get_patient_by_phone(self.conn, phone):
            raise ClinicError(f"A patient with phone {phone} is already registered.")
        with self.conn:
            return patient_repo.add_patient(self.conn, full_name, phone, age)

    def update_patient(self, patient_id: int, **changes) -> dict:
        unknown = set(changes) - {"full_name", "phone", "age"}
        if unknown:
            raise ClinicError(
                f"Unknown patient field(s): {', '.join(sorted(unknown))}.")
        patient = patient_repo.get_patient(self.conn, patient_id)
        if patient is None:
            raise ClinicError(f"Patient #{patient_id} does not exist.")
        if "full_name" in changes:
            changes["full_name"] = self._require_text(changes["full_name"], "Patient name")
        if "phone" in changes:
            changes["phone"] = self._validate_phone(changes["phone"])
            existing = patient_repo.get_patient_by_phone(self.conn, changes["phone"])
            if existing and existing["id"] != patient_id:
                raise ClinicError(
                    f"A patient with phone {changes['phone']} is already registered."
                )
        if "age" in changes:
            changes["age"] = self._validate_age(changes["age"])
        with self.conn:
            patient_repo.update_patient(self.conn, patient_id, **changes)
        return patient_repo.get_patient(self.conn, patient_id)

    def search_patients(self, keyword: str) -> list[dict]:
        keyword = self._require_text(keyword, "Search keyword")
        return patient_repo.search_patients(self.conn, keyword)

    def list_patients(self) -> list[dict]:
        return patient_repo.list_patients(self.conn)

    def delete_patient(self, patient_id: int) -> None:
        if patient_repo.get_patient(self.conn, patient_id) is None:
            raise ClinicError(f"Patient #{patient_id} does not exist.")
        try:
            with self.conn:
                patient_repo.delete_patient(self.conn, patient_id)
        except sqlite3.IntegrityError:
            raise ClinicError(
                "Cannot delete this patient: appointment records exist for them."
            )

    # ------------------------------------------------------------- doctors
    def register_doctor(self, full_name: str, specialty: str, license_no: str) -> int:
        full_name = self._require_text(full_name, "Doctor name")
        specialty = self._require_text(specialty, "Specialty")
        license_no = self._require_text(license_no, "License number")
        if doctor_repo.get_doctor_by_license(self.conn, license_no):
            raise ClinicError(
                f"A doctor with license {license_no} is already registered."
            )
        with self.conn:
            return doctor_repo.add_doctor(self.conn, full_name, specialty, license_no)

    def update_doctor(self, doctor_id: int, **changes) -> dict:
        unknown = set(changes) - {"full_name", "specialty", "license_no"}
        if unknown:
            raise ClinicError(
                f"Unknown doctor field(s): {', '.join(sorted(unknown))}.")
        doctor = doctor_repo.get_doctor(self.conn, doctor_id)
        if doctor is None:
            raise ClinicError(f"Doctor #{doctor_id} does not exist.")
        for field in ("full_name", "specialty", "license_no"):
            if field in changes:
                changes[field] = self._require_text(changes[field], field)
        if "license_no" in changes:
            existing = doctor_repo.get_doctor_by_license(self.conn, changes["license_no"])
            if existing and existing["id"] != doctor_id:
                raise ClinicError(
                    f"A doctor with license {changes['license_no']} is already registered."
                )
        with self.conn:
            doctor_repo.update_doctor(self.conn, doctor_id, **changes)
        return doctor_repo.get_doctor(self.conn, doctor_id)

    def search_doctors(self, keyword: str) -> list[dict]:
        keyword = self._require_text(keyword, "Search keyword")
        return doctor_repo.search_doctors(self.conn, keyword)

    def list_doctors(self) -> list[dict]:
        return doctor_repo.list_doctors(self.conn)

    def delete_doctor(self, doctor_id: int) -> None:
        if doctor_repo.get_doctor(self.conn, doctor_id) is None:
            raise ClinicError(f"Doctor #{doctor_id} does not exist.")
        try:
            with self.conn:
                doctor_repo.delete_doctor(self.conn, doctor_id)
        except sqlite3.IntegrityError:
            raise ClinicError(
                "Cannot delete this doctor: appointment records exist for them."
            )

    # -------------------------------------------------------- appointments
    def book_appointment(
        self, patient_id: int, doctor_id: int, appointment_date: str, time_slot: str
    ) -> int:
        appointment_date = self._validate_date(appointment_date)
        time_slot = self._validate_time_slot(time_slot)
        if patient_repo.get_patient(self.conn, patient_id) is None:
            raise ClinicError(f"Patient #{patient_id} does not exist.")
        doctor = doctor_repo.get_doctor(self.conn, doctor_id)
        if doctor is None:
            raise ClinicError(f"Doctor #{doctor_id} does not exist.")
        with self.conn:
            conflict = appointment_repo.find_conflict(
                self.conn, doctor_id, appointment_date, time_slot
            )
            if conflict:
                raise ClinicError(
                    f"Double booking prevented: {doctor['full_name']} already has "
                    f"a booked appointment on {appointment_date} at {time_slot}."
                )
            return appointment_repo.book_appointment(
                self.conn, patient_id, doctor_id, appointment_date, time_slot
            )

    def reschedule_appointment(
        self, appointment_id: int, new_date: str, new_time_slot: str
    ) -> dict:
        new_date = self._validate_date(new_date)
        new_time_slot = self._validate_time_slot(new_time_slot)
        appointment = appointment_repo.get_appointment(self.conn, appointment_id)
        if appointment is None:
            raise ClinicError(f"Appointment #{appointment_id} does not exist.")
        if appointment["status"] != "BOOKED":
            raise ClinicError(
                f"Only a BOOKED appointment can be rescheduled "
                f"(this one is {appointment['status']})."
            )
        with self.conn:
            conflict = appointment_repo.find_conflict(
                self.conn,
                appointment["doctor_id"],
                new_date,
                new_time_slot,
                exclude_appointment_id=appointment_id,
            )
            if conflict:
                raise ClinicError(
                    f"Double booking prevented: the doctor already has a booked "
                    f"appointment on {new_date} at {new_time_slot}."
                )
            appointment_repo.reschedule_appointment(
                self.conn, appointment_id, new_date, new_time_slot
            )
        return appointment_repo.get_appointment(self.conn, appointment_id)

    def _change_status(self, appointment_id: int, new_status: str) -> dict:
        appointment = appointment_repo.get_appointment(self.conn, appointment_id)
        if appointment is None:
            raise ClinicError(f"Appointment #{appointment_id} does not exist.")
        if appointment["status"] != "BOOKED":
            raise ClinicError(
                f"Appointment #{appointment_id} is already {appointment['status']} "
                f"and cannot become {new_status}."
            )
        with self.conn:
            appointment_repo.set_status(self.conn, appointment_id, new_status)
        return appointment_repo.get_appointment(self.conn, appointment_id)

    def complete_appointment(self, appointment_id: int) -> dict:
        return self._change_status(appointment_id, "COMPLETED")

    def cancel_appointment(self, appointment_id: int) -> dict:
        return self._change_status(appointment_id, "CANCELLED")

    # ------------------------------------------------------------- reports
    def patient_history(self, patient_id: int) -> list[dict]:
        if patient_repo.get_patient(self.conn, patient_id) is None:
            raise ClinicError(f"Patient #{patient_id} does not exist.")
        return appointment_repo.patient_history(self.conn, patient_id)

    def doctor_schedule(self, doctor_id: int, appointment_date: str) -> list[dict]:
        appointment_date = self._validate_date(appointment_date)
        if doctor_repo.get_doctor(self.conn, doctor_id) is None:
            raise ClinicError(f"Doctor #{doctor_id} does not exist.")
        return appointment_repo.doctor_schedule(self.conn, doctor_id, appointment_date)

    def clinic_analytics(self) -> dict:
        return {
            "appointments_per_doctor": appointment_repo.appointments_per_doctor(self.conn),
            "status_counts": appointment_repo.status_counts(self.conn),
        }
