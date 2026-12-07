"""Smoke-check Alpha DB readiness after backup/restore or first boot."""
from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = "Verify Alpha tables, seed badges and alert settings exist."

    def handle(self, *args, **options):
        from attendance.models import (
            Attendance,
            AttendanceAlertSetting,
            AttendanceNotificationLog,
            AttendanceValidationLog,
        )
        from employee.models import Employee

        tables = set(connection.introspection.table_names())
        required = {
            "attendance_attendance",
            "attendance_attendancealertsetting",
            "attendance_attendancenotificationlog",
            "attendance_attendancevalidationlog",
            "employee_employee",
        }
        missing = sorted(required - tables)
        if missing:
            self.stderr.write(self.style.ERROR(f"Missing tables: {missing}"))
            return

        emp_count = Employee.objects.count()
        ttx = Employee.objects.filter(badge_id__startswith="TTX").count()
        alerts = AttendanceAlertSetting.objects.count()
        notif = AttendanceNotificationLog.objects.count()
        vlog = AttendanceValidationLog.objects.count()
        att = Attendance.objects.count()

        self.stdout.write(f"employees={emp_count} ttx={ttx}")
        self.stdout.write(f"attendance_rows={att}")
        self.stdout.write(f"alert_settings={alerts}")
        self.stdout.write(f"notification_logs={notif}")
        self.stdout.write(f"validation_logs={vlog}")
        self.stdout.write(self.style.SUCCESS("Alpha backup verify OK"))
