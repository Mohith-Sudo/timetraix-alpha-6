"""
Apply / repair Alpha fixed shift + alert policy.

  python manage.py ensure_timetraix_policy
"""

from django.core.management.base import BaseCommand

from attendance.timetraix_shift import ensure_timetraix_shift_policy


class Command(BaseCommand):
    help = (
        "Ensure Alpha Standard shift is 09:00–18:00 (Mon–Fri), "
        "assign it to pilot employees, enable late/early tracking, "
        "and set missed-logout deadline to 18:00."
    )

    def handle(self, *args, **options):
        summary = ensure_timetraix_shift_policy(assign_employees=True)
        self.stdout.write(
            self.style.SUCCESS(
                "Alpha policy ready: "
                f"shift_id={summary['shift_id']}, "
                f"schedules={summary['schedules']}, "
                f"employees_assigned={summary['employees_assigned']}, "
                f"attendances_backfilled={summary['attendances_backfilled']}, "
                f"missed_logout_deadline=18:00, "
                f"tracking={summary['tracking_enabled']}"
            )
        )
