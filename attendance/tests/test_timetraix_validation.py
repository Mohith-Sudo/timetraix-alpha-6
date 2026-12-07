"""Unit tests for Alpha (Vinayak) attendance validation rules."""
from datetime import date, time
from unittest.mock import MagicMock

from django.test import SimpleTestCase, TestCase

from attendance.timetraix_validation import (
    validate_clock_out,
    validate_employee_for_punch,
    validate_logout_after_login,
    validate_no_duplicate_login,
    validate_required_punch_fields,
)


class TimetraixValidationPureTests(SimpleTestCase):
    def test_logout_after_login_ok(self):
        day = date(2026, 11, 17)
        out = validate_logout_after_login(day, time(9, 0), day, time(18, 0))
        self.assertTrue(out.ok)

    def test_logout_before_login_fails(self):
        day = date(2026, 11, 17)
        out = validate_logout_after_login(day, time(18, 0), day, time(9, 0))
        self.assertFalse(out.ok)
        self.assertEqual(out.code, "logout_before_login")

    def test_logout_without_login_fails(self):
        day = date(2026, 11, 17)
        out = validate_logout_after_login(None, None, day, time(18, 0))
        self.assertFalse(out.ok)
        self.assertEqual(out.code, "logout_without_login")

    def test_required_fields(self):
        out = validate_required_punch_fields(
            employee=None, attendance_date=None, clock_in=None
        )
        self.assertFalse(out.ok)
        self.assertEqual(out.code, "required_fields")

    def test_inactive_employee(self):
        emp = MagicMock(is_active=False, employee_work_info=object())
        out = validate_employee_for_punch(emp)
        self.assertFalse(out.ok)
        self.assertEqual(out.code, "inactive_employee")

    def test_duplicate_login_when_online(self):
        emp = MagicMock()
        emp.check_online.return_value = True
        out = validate_no_duplicate_login(emp, date.today())
        self.assertFalse(out.ok)
        self.assertEqual(out.code, "duplicate_login")

    def test_clock_out_without_open_login(self):
        emp = MagicMock(is_active=True, employee_work_info=object())
        emp.check_online.return_value = False
        out = validate_clock_out(emp)
        self.assertFalse(out.ok)
        self.assertEqual(out.code, "logout_without_login")


class TimetraixValidationDbTests(TestCase):
    def test_validation_log_model_persists(self):
        from attendance.models import AttendanceValidationLog

        row = AttendanceValidationLog.objects.create(
            code="duplicate_login",
            message="test",
            source="test",
        )
        self.assertTrue(AttendanceValidationLog.objects.filter(id=row.id).exists())
