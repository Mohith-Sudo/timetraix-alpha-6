"""
Alpha BRD coverage for Yellapa backend rules:
BR-04 identity, BR-05 sequence, BR-06 late minutes, BR-07 first→last,
BR-08 missed / pending logout.
"""

from datetime import date, datetime, time, timedelta
from unittest.mock import MagicMock

from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from attendance.methods.attendance_rules import (
    employee_is_active,
    first_last_worked_hhmm,
    first_last_worked_seconds,
    late_minutes,
    mark_pending_missed_logouts,
    punch_denied_reason,
    resolve_shift_end_datetime,
)
from attendance.methods.missed_logout import is_missed_logout
from attendance.models import Attendance, AttendanceActivity, AttendanceGeneralSetting
from base.models import EmployeeShift, EmployeeShiftDay, EmployeeShiftSchedule
from horilla.testkit import make_company, make_employee, make_user


class ActiveAndSequenceRuleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.company = make_company("Alpha Rules Co")
        cls.shift = EmployeeShift.objects.create(employee_shift="Day")
        cls.shift.company_id.add(cls.company)
        for day in ("monday", "tuesday", "wednesday", "thursday", "friday"):
            EmployeeShiftSchedule.objects.create(
                shift_id=cls.shift,
                day=EmployeeShiftDay.objects.get(day=day),
                start_time=time(9, 0),
                end_time=time(18, 0),
                minimum_working_hour="08:00",
            )
        AttendanceGeneralSetting.objects.get_or_create(
            company_id=cls.company, defaults={"enable_check_in": True}
        )
        AttendanceGeneralSetting.objects.get_or_create(
            company_id=None, defaults={"enable_check_in": True}
        )
        cls.user = make_user("yellapa_worker")
        cls.employee = make_employee(
            company=cls.company,
            email="yellapa.worker@timetraix.test",
            first_name="Yellapa",
            last_name="Worker",
            user=cls.user,
            shift=cls.shift,
        )

    def test_inactive_employee_is_rejected(self):
        self.employee.is_active = False
        self.employee.save(update_fields=["is_active"])
        self.assertFalse(employee_is_active(self.employee))
        reason = punch_denied_reason(self.employee, event="clock_in")
        self.assertIn("Inactive", str(reason))

    def test_duplicate_login_is_rejected_while_open(self):
        today = date.today()
        if today.weekday() >= 5:
            today = today - timedelta(days=today.weekday() - 4)
        day = EmployeeShiftDay.objects.get(day=today.strftime("%A").lower())
        Attendance.objects.create(
            employee_id=self.employee,
            attendance_date=today,
            attendance_clock_in_date=today,
            attendance_clock_in=time(9, 0),
            attendance_day=day,
            shift_id=self.shift,
            attendance_worked_hour="00:00",
            minimum_hour="08:00",
        )
        AttendanceActivity.objects.create(
            employee_id=self.employee,
            attendance_date=today,
            clock_in_date=today,
            shift_day=day,
            clock_in=timezone.make_aware(datetime.combine(today, time(9, 0))),
            in_datetime=timezone.make_aware(datetime.combine(today, time(9, 0))),
        )
        reason = punch_denied_reason(self.employee, event="clock_in")
        self.assertIn("already checked in", str(reason))

    def test_logout_without_login_is_rejected(self):
        reason = punch_denied_reason(self.employee, event="clock_out")
        self.assertIn("No open check-in", str(reason))


class LateAndWorkingTimeHelperTests(SimpleTestCase):
    def _attendance(self, clock_in, clock_out=None, in_date=None, out_date=None):
        att = MagicMock()
        att.attendance_clock_in = clock_in
        att.attendance_clock_out = clock_out
        att.attendance_clock_in_date = in_date or date(2026, 11, 17)
        att.attendance_clock_out_date = out_date or date(2026, 11, 17)
        att.shift_id = None
        att.attendance_day = None
        return att

    def test_late_minutes_after_threshold(self):
        att = self._attendance(time(9, 15))
        self.assertEqual(late_minutes(att, shift_start_time=time(9, 0), grace_seconds=0), 15)

    def test_late_minutes_respects_grace(self):
        att = self._attendance(time(9, 10))
        self.assertEqual(
            late_minutes(att, shift_start_time=time(9, 0), grace_seconds=15 * 60), 0
        )

    def test_first_last_worked_hours(self):
        att = self._attendance(time(9, 0), time(18, 0))
        self.assertEqual(first_last_worked_seconds(att), 9 * 3600)
        self.assertEqual(first_last_worked_hhmm(att), "09:00")


class MissedLogoutPredicateTests(SimpleTestCase):
    def test_open_past_deadline_is_missed(self):
        att = MagicMock()
        att.attendance_clock_in = time(9, 0)
        att.attendance_clock_out = None
        shift_end = timezone.make_aware(datetime(2026, 11, 17, 18, 0))
        now = timezone.make_aware(datetime(2026, 11, 17, 18, 30))
        self.assertTrue(
            is_missed_logout(att, shift_end, grace_seconds=0, current_datetime=now)
        )

    def test_within_grace_is_not_missed(self):
        att = MagicMock()
        att.attendance_clock_in = time(9, 0)
        att.attendance_clock_out = None
        shift_end = timezone.make_aware(datetime(2026, 11, 17, 18, 0))
        now = timezone.make_aware(datetime(2026, 11, 17, 18, 10))
        self.assertFalse(
            is_missed_logout(att, shift_end, grace_seconds=15 * 60, current_datetime=now)
        )

    def test_completed_logout_is_not_missed(self):
        att = MagicMock()
        att.attendance_clock_in = time(9, 0)
        att.attendance_clock_out = time(18, 0)
        shift_end = timezone.make_aware(datetime(2026, 11, 17, 18, 0))
        self.assertFalse(is_missed_logout(att, shift_end, grace_seconds=0))


class MarkPendingMissedLogoutTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.company = make_company("Missed Logout Co")
        cls.shift = EmployeeShift.objects.create(employee_shift="ML Day")
        cls.shift.company_id.add(cls.company)
        # Use a fixed weekday schedule for the attendance date we create.
        cls.day = EmployeeShiftDay.objects.get(day="monday")
        EmployeeShiftSchedule.objects.create(
            shift_id=cls.shift,
            day=cls.day,
            start_time=time(9, 0),
            end_time=time(18, 0),
            minimum_working_hour="08:00",
        )
        cls.employee = make_employee(
            company=cls.company,
            email="pending@timetraix.test",
            first_name="Pending",
            shift=cls.shift,
        )

    def test_marks_open_attendance_after_shift_end(self):
        # Monday 2026-11-16
        attendance_date = date(2026, 11, 16)
        attendance = Attendance.objects.create(
            employee_id=self.employee,
            attendance_date=attendance_date,
            attendance_clock_in_date=attendance_date,
            attendance_clock_in=time(9, 0),
            attendance_day=self.day,
            shift_id=self.shift,
            attendance_worked_hour="00:00",
            minimum_hour="08:00",
            is_missed_logout=False,
        )
        shift_end = resolve_shift_end_datetime(attendance)
        self.assertIsNotNone(shift_end)
        now = shift_end + timedelta(minutes=30)
        marked = mark_pending_missed_logouts(current_datetime=now)
        attendance.refresh_from_db()
        self.assertIn(attendance.pk, marked)
        self.assertTrue(attendance.is_missed_logout)
