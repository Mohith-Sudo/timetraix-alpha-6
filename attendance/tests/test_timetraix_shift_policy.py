"""Alpha fixed 09:00–18:00 shift policy tests."""

from datetime import time

from django.test import TestCase

from attendance.models import AttendanceAlertSetting
from attendance.timetraix_shift import (
    TIMETRAIX_END,
    TIMETRAIX_SHIFT_NAME,
    TIMETRAIX_START,
    ensure_timetraix_shift_policy,
    get_timetraix_shift,
    resolve_employee_shift,
)
from base.models import EmployeeShiftSchedule, TrackLateComeEarlyOut
from horilla.testkit import make_company, make_employee, make_user


class TimetraixShiftPolicyTests(TestCase):
    def test_ensure_creates_fixed_weekday_schedules(self):
        summary = ensure_timetraix_shift_policy(assign_employees=False)
        shift = get_timetraix_shift()
        self.assertIsNotNone(shift)
        self.assertEqual(shift.employee_shift, TIMETRAIX_SHIFT_NAME)
        self.assertEqual(summary["schedules"], 5)

        schedules = EmployeeShiftSchedule.objects.filter(shift_id=shift)
        self.assertEqual(schedules.count(), 5)
        for schedule in schedules:
            self.assertEqual(schedule.start_time, TIMETRAIX_START)
            self.assertEqual(schedule.end_time, TIMETRAIX_END)

        alert = AttendanceAlertSetting.objects.filter(company_id__isnull=True).first()
        self.assertIsNotNone(alert)
        self.assertEqual(alert.missed_logout_deadline, time(18, 0))
        self.assertIn("hr@viproveinfotech.in", (alert.hr_recipient_emails or "").lower())
        self.assertTrue(TrackLateComeEarlyOut.objects.filter(is_enable=True).exists())
        shift = get_timetraix_shift()
        self.assertIsNotNone(shift.grace_time_id)
        self.assertEqual(shift.grace_time_id.allowed_time_in_secs, 30 * 60)
        self.assertTrue(shift.grace_time_id.allowed_clock_in)
        self.assertFalse(shift.grace_time_id.allowed_clock_out)

    def test_resolve_assigns_shift_when_missing(self):
        company = make_company("Alpha Shift Co")
        user = make_user("ttx_shift_user")
        employee = make_employee(
            company=company,
            email="ttx.shift@timetraix.test",
            first_name="Ttx",
            last_name="Shift",
            user=user,
            shift=None,
        )
        employee.badge_id = "TTX099"
        employee.save(update_fields=["badge_id"])
        info = employee.employee_work_info
        info.shift_id = None
        info.save(update_fields=["shift_id"])

        shift = resolve_employee_shift(employee, assign_if_missing=True)
        info.refresh_from_db()
        self.assertIsNotNone(shift)
        self.assertEqual(shift.employee_shift, TIMETRAIX_SHIFT_NAME)
        self.assertEqual(info.shift_id_id, shift.pk)

    def test_schedule_times_cannot_drift_on_save(self):
        ensure_timetraix_shift_policy(assign_employees=False)
        shift = get_timetraix_shift()
        schedule = EmployeeShiftSchedule.objects.filter(shift_id=shift).first()
        schedule.start_time = time(10, 0)
        schedule.end_time = time(17, 0)
        schedule.save()
        schedule.refresh_from_db()
        self.assertEqual(schedule.start_time, TIMETRAIX_START)
        self.assertEqual(schedule.end_time, TIMETRAIX_END)
