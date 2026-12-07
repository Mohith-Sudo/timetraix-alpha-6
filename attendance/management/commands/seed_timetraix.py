"""
Alpha dummy-data seeder (Vinayak - Database & Integration)

Copy this file to:  attendance/management/commands/seed_timetraix.py
Run with:           python manage.py seed_timetraix

Creates ONLY dummy data (BRD section 19: no real employee data in development):
  * 1 department + 1 job position
  * 12 dummy employees TTX001..TTX012 (TTX011 inactive for TC-16)
  * 1 holiday for the holiday-calendar tests (TC-08/TC-10 style checks)

Attendance events are NOT inserted directly, because Horilla's Attendance model
runs its own validation/save logic. Create them through the real clock-in/out
screen (or the scenario table printed at the end) so server-side timestamps
are exercised, which is what BR-03 requires.

STATUS: written against the Horilla 2.0 models but NOT executed (no Django in
the authoring sandbox). Run on a throwaway DB first and fix any field errors
the command prints; every record is wrapped in try/except so one failure does
not stop the rest.
"""
from datetime import date

from django.core.management.base import BaseCommand
from django.db import transaction

from attendance.timetraix_shift import ensure_timetraix_shift_policy, get_timetraix_shift
from base.models import Department, Holidays, JobPosition
from employee.models import Employee, EmployeeWorkInformation

# (badge_id, first, last, active, scenario note)
EMPLOYEES = [
    ("TTX001", "Asha", "Rao", True, "TC-01 on-time login 8:55"),
    ("TTX002", "Bharat", "Nair", True, "TC-02 late login 9:15"),
    ("TTX003", "Chitra", "Iyer", True, "TC-03 logout 18:00"),
    ("TTX004", "Dev", "Patil", True, "TC-04 forgets logout"),
    ("TTX005", "Esha", "Gowda", True, "TC-05 duplicate login"),
    ("TTX006", "Farhan", "Khan", True, "TC-06 logout without login"),
    ("TTX007", "Gita", "Menon", True, "TC-08 no login -> potentially absent"),
    ("TTX008", "Harsh", "Shetty", True, "TC-09 Sunday login"),
    ("TTX009", "Isha", "Reddy", True, "TC-10 approved leave"),
    ("TTX010", "Jay", "Kulkarni", True, "TC-12 HR correction"),
    ("TTX011", "Kiran", "Hegde", False, "TC-16 inactive employee"),
    ("TTX012", "Lata", "Bhat", True, "TC-14 concurrent submissions"),
]


class Command(BaseCommand):
    help = "Seed dummy Alpha pilot data (employees, department, holiday)."

    @transaction.atomic
    def handle(self, *args, **options):
        # Fixed 09:00–18:00 shift + late/early tracking + missed-logout deadline.
        policy = ensure_timetraix_shift_policy(assign_employees=False)
        shift = get_timetraix_shift()
        self.stdout.write(
            f"policy shift_id={policy['shift_id']} schedules={policy['schedules']}"
        )

        dept, _ = Department.objects.get_or_create(department="Alpha Pilot")
        position, _ = JobPosition.objects.get_or_create(
            job_position="Trainee Developer", department_id=dept
        )

        created = 0
        for i, (badge, first, last, active, note) in enumerate(EMPLOYEES, start=1):
            try:
                existing = Employee.objects.filter(badge_id=badge).first()
                if existing:
                    info = EmployeeWorkInformation.objects.filter(
                        employee_id=existing
                    ).first()
                    if info and shift and info.shift_id_id != shift.pk:
                        info.shift_id = shift
                        info.save(update_fields=["shift_id"])
                        self.stdout.write(f"update {badge} → Alpha Standard shift")
                    else:
                        self.stdout.write(f"skip   {badge} (already exists)")
                    continue
                emp = Employee(
                    badge_id=badge,
                    employee_first_name=first,
                    employee_last_name=last,
                    email=f"{badge.lower()}@example.invalid",  # never a real address
                    phone=f"90000{i:05d}",
                )
                emp.save()  # Horilla creates the login user + work-info row
                info = EmployeeWorkInformation.objects.get(employee_id=emp)
                info.department_id = dept
                info.job_position_id = position
                info.email = emp.email
                info.date_joining = date(2026, 1, 1)
                if shift is not None:
                    info.shift_id = shift
                info.save()
                if not active:
                    emp.is_active = False
                    emp.save()
                created += 1
                self.stdout.write(f"create {badge}  {first} {last}  [{note}]")
            except Exception as exc:  # keep going, report at the end
                self.stderr.write(f"FAILED {badge}: {exc}")

        # Assign Alpha Standard to any remaining unassigned / TTX employees.
        ensure_timetraix_shift_policy(assign_employees=True)

        try:
            Holidays.objects.get_or_create(
                name="Alpha Test Holiday",
                start_date=date(2026, 11, 20),
                end_date=date(2026, 11, 20),
            )
        except Exception as exc:
            self.stderr.write(f"FAILED holiday: {exc}")

        self.stdout.write(self.style.SUCCESS(f"Done. {created} employees created."))
        self.stdout.write(
            "Shift is fixed 09:00–18:00. Late after 09:00, early-out before 18:00, "
            "missed logout after 18:00. Punch through clock-in/out to exercise BR-03."
        )