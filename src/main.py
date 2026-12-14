"""Interactive CLI for the Clinic Appointment & Patient Records System.

IT Simplera — Python Development, Week 3 Task 3
Author: Muhammad Hashir

Run from the project root:
    python -m src.main            # interactive menu (uses clinic.db)
    python -m src.main --demo     # seed sample data and print reports
"""

import sys
from datetime import date, timedelta

from tabulate import tabulate

from src.db.connection import DEFAULT_DB_PATH, get_connection, init_db
from src.services.clinic_service import ClinicError, ClinicService

MENU = """
================ Clinic Appointment System ================
 1. Register patient          8. Complete appointment
 2. List patients             9. Cancel appointment
 3. Search patients          10. Patient visit history
 4. Register doctor          11. Doctor daily schedule
 5. List doctors             12. Clinic analytics report
 6. Book appointment          0. Exit
 7. Reschedule appointment
===========================================================
"""


def print_table(rows: list[dict], empty_message: str = "No records found.") -> None:
    if not rows:
        print(empty_message)
        return
    print(tabulate(rows, headers="keys", tablefmt="grid"))


def ask_int(prompt: str) -> int:
    while True:
        value = input(prompt).strip()
        try:
            return int(value)
        except ValueError:
            print("Please enter a whole number.")


def run_menu(service: ClinicService) -> None:
    while True:
        print(MENU)
        choice = input("Choose an option: ").strip()
        try:
            if choice == "0":
                print("Goodbye.")
                return
            elif choice == "1":
                patient_id = service.register_patient(
                    input("Patient full name: "),
                    input("Phone number: "),
                    ask_int("Age: "),
                )
                print(f"Patient registered with ID {patient_id}.")
            elif choice == "2":
                print_table(service.list_patients(), "No patients registered yet.")
            elif choice == "3":
                print_table(service.search_patients(input("Search name or phone: ")))
            elif choice == "4":
                doctor_id = service.register_doctor(
                    input("Doctor full name: "),
                    input("Specialty: "),
                    input("License number: "),
                )
                print(f"Doctor registered with ID {doctor_id}.")
            elif choice == "5":
                print_table(service.list_doctors(), "No doctors registered yet.")
            elif choice == "6":
                appointment_id = service.book_appointment(
                    ask_int("Patient ID: "),
                    ask_int("Doctor ID: "),
                    input("Date (YYYY-MM-DD): ").strip(),
                    input("Time slot (HH:MM, 24-hour): ").strip(),
                )
                print(f"Appointment booked with ID {appointment_id}.")
            elif choice == "7":
                updated = service.reschedule_appointment(
                    ask_int("Appointment ID: "),
                    input("New date (YYYY-MM-DD): ").strip(),
                    input("New time slot (HH:MM): ").strip(),
                )
                print(f"Rescheduled to {updated['appointment_date']} "
                      f"at {updated['time_slot']}.")
            elif choice == "8":
                service.complete_appointment(ask_int("Appointment ID: "))
                print("Appointment marked COMPLETED.")
            elif choice == "9":
                service.cancel_appointment(ask_int("Appointment ID: "))
                print("Appointment CANCELLED. The slot is free again.")
            elif choice == "10":
                print_table(
                    service.patient_history(ask_int("Patient ID: ")),
                    "No appointments for this patient yet.",
                )
            elif choice == "11":
                print_table(
                    service.doctor_schedule(
                        ask_int("Doctor ID: "),
                        input("Date (YYYY-MM-DD): ").strip(),
                    ),
                    "No appointments for this doctor on that date.",
                )
            elif choice == "12":
                print_analytics(service)
            else:
                print("Invalid option. Please choose a number from the menu.")
        except ClinicError as error:
            print(f"Error: {error}")


def print_analytics(service: ClinicService) -> None:
    analytics = service.clinic_analytics()
    print("\nAppointments per doctor:")
    print_table(analytics["appointments_per_doctor"], "No appointments yet.")
    print("\nCompletion vs. cancellation:")
    print_table(analytics["status_counts"], "No appointments yet.")


def run_demo(service: ClinicService) -> None:
    """Seed sample data and demonstrate booking, conflicts, and reports."""
    print("=== Clinic System Demo ===\n")

    dr_ahmed = service.register_doctor("Dr. Ahmed Khan", "Cardiology", "LIC-1001")
    dr_sana = service.register_doctor("Dr. Sana Tariq", "Pediatrics", "LIC-1002")
    ali = service.register_patient("Ali Raza", "+92 300 1234567", 34)
    fatima = service.register_patient("Fatima Noor", "+92 321 7654321", 28)
    bilal = service.register_patient("Bilal Hussain", "+92 333 9998887", 45)

    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    day_after = (date.today() + timedelta(days=2)).isoformat()

    first = service.book_appointment(ali, dr_ahmed, tomorrow, "10:00")
    service.book_appointment(fatima, dr_sana, tomorrow, "11:30")
    third = service.book_appointment(bilal, dr_ahmed, tomorrow, "12:00")
    service.book_appointment(ali, dr_sana, day_after, "09:00")
    print(f"Booked 4 appointments for {tomorrow} and {day_after}.")

    print("\nTrying to double-book Dr. Ahmed Khan tomorrow at 10:00 ...")
    try:
        service.book_appointment(bilal, dr_ahmed, tomorrow, "10:00")
    except ClinicError as error:
        print(f"Correctly rejected: {error}")

    service.complete_appointment(first)
    service.cancel_appointment(third)
    print("\nCompleted appointment #1 and cancelled appointment #3.")

    print(f"\nDr. Ahmed Khan's schedule for {tomorrow}:")
    print_table(service.doctor_schedule(dr_ahmed, tomorrow))

    print("\nAli Raza's visit history:")
    print_table(service.patient_history(ali))

    print_analytics(service)


def main() -> None:
    # Demo mode runs on an in-memory database so it can be repeated safely
    # without touching the real clinic.db file.
    db_path = ":memory:" if "--demo" in sys.argv else DEFAULT_DB_PATH
    conn = get_connection(db_path)
    init_db(conn)
    service = ClinicService(conn)
    try:
        if "--demo" in sys.argv:
            run_demo(service)
        else:
            run_menu(service)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
