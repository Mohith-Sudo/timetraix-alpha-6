"""Manual fallback when the scheduler process is not running."""

from django.core.management.base import BaseCommand

from attendance.timetraix_notify import scan_pending_logouts


class Command(BaseCommand):
    help = (
        "Send Alpha pending-logout alerts and retry failed attendance mail. "
        "Use this when `python manage.py run_scheduler` is down. "
        "Does nothing for pending logout until an HR deadline is saved on "
        "Attendance alert settings. See attendance/TIMETRAIX_DEPLOYMENT.md "
        "and attendance/timetraix_notify.py for the deployment checklist."
    )

    def handle(self, *args, **options):
        result = scan_pending_logouts()
        self.stdout.write(
            self.style.SUCCESS(
                "Pending logout alerts sent: {alerted}. Failed messages retried: {retried}.".format(
                    **result
                )
            )
        )
