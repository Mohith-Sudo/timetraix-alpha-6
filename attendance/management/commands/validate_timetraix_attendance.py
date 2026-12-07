"""Scan attendance rows and print Alpha validation anomalies."""
from datetime import date, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from attendance.models import Attendance
from attendance.timetraix_validation import validate_attendance_record


class Command(BaseCommand):
    help = "Validate Alpha attendance rules for a date range."

    def add_arguments(self, parser):
        parser.add_argument(
            "--days",
            type=int,
            default=7,
            help="How many past days to scan (default 7).",
        )

    def handle(self, *args, **options):
        days = options["days"]
        end = timezone.localdate()
        start = end - timedelta(days=max(days - 1, 0))
        qs = Attendance.objects.filter(
            attendance_date__gte=start, attendance_date__lte=end
        ).select_related("employee_id")
        failed = 0
        for att in qs:
            outcome = validate_attendance_record(att, source="scan")
            if not outcome.ok:
                failed += 1
                self.stdout.write(
                    f"FAIL {att.attendance_date} {att.employee_id}: "
                    f"{outcome.code} — {outcome.message}"
                )
        self.stdout.write(
            self.style.SUCCESS(
                f"Scanned {qs.count()} rows from {start} to {end}. Failures: {failed}"
            )
        )
