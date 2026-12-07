"""Export Alpha daily/monthly report feeds as JSON (stdout or file)."""
import json
from datetime import date

from django.core.management.base import BaseCommand
from django.core.serializers.json import DjangoJSONEncoder
from django.utils import timezone

from attendance.timetraix_reports import (
    timetraix_attendance_anomalies,
    timetraix_daily_feed,
    timetraix_month_bounds,
    timetraix_monthly_feed,
)


class Command(BaseCommand):
    help = "Print Alpha daily + monthly report data feeds as JSON."

    def add_arguments(self, parser):
        parser.add_argument(
            "--date",
            type=str,
            default="",
            help="Anchor date YYYY-MM-DD (default today).",
        )
        parser.add_argument(
            "--out",
            type=str,
            default="",
            help="Optional output file path.",
        )

    def handle(self, *args, **options):
        day = (
            date.fromisoformat(options["date"])
            if options["date"]
            else timezone.localdate()
        )
        month_start, month_end = timetraix_month_bounds(day)
        payload = {
            "anchor_date": day.isoformat(),
            "daily": timetraix_daily_feed(day, day),
            "monthly": timetraix_monthly_feed(month_start, month_end),
            "anomalies": timetraix_attendance_anomalies(day),
        }
        text = json.dumps(payload, cls=DjangoJSONEncoder, indent=2, default=str)
        out = options["out"]
        if out:
            with open(out, "w", encoding="utf-8") as fh:
                fh.write(text)
            self.stdout.write(self.style.SUCCESS(f"Wrote {out}"))
        else:
            self.stdout.write(text)
