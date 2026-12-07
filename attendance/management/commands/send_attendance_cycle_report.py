"""Manual / fallback runner for the 26th→25th attendance cycle Excel."""

from datetime import datetime

from django.core.management.base import BaseCommand, CommandError

from attendance.cycle_report import run_monthly_cycle_report


class Command(BaseCommand):
    help = (
        "Generate the 26th→25th attendance cycle Excel, store it for HR "
        "download, and email HR/admin recipients. The scheduler runs this "
        "automatically on the 25th; use --force to run on any day."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--force",
            action="store_true",
            help="Generate and email even when today is not the cycle end day.",
        )
        parser.add_argument(
            "--date",
            type=str,
            default="",
            help="Treat this YYYY-MM-DD as 'today' when choosing the cycle (testing).",
        )

    def handle(self, *args, **options):
        on_date = None
        if options["date"]:
            try:
                on_date = datetime.strptime(options["date"], "%Y-%m-%d").date()
            except ValueError as exc:
                raise CommandError("Use --date YYYY-MM-DD") from exc

        result = run_monthly_cycle_report(force=options["force"], on_date=on_date)
        if result.get("skipped"):
            self.stdout.write(
                self.style.WARNING(
                    f"Skipped ({result.get('reason')}) for {result.get('date')}. "
                    "Pass --force to run anyway."
                )
            )
            return

        for row in result.get("results", []):
            status = "emailed" if row.get("emailed") else "not emailed"
            self.stdout.write(
                f"company={row.get('company')!r} report_id={row.get('report_id')} "
                f"{status}: {row.get('detail')}"
            )
        self.stdout.write(self.style.SUCCESS("Attendance cycle report run finished."))
