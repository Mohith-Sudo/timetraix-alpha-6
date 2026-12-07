"""
Alpha (Vinayak) – attendance data validation.

BRD rules covered here:
  BR-04  valid / active employee
  BR-05  no duplicate login same day; logout without login blocked
  BR-03  required punch fields; logout datetime after login

Call these helpers from punch views/forms. Violations are optionally written to
AttendanceValidationLog for audit evidence.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time
from typing import Optional

from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


@dataclass
class ValidationOutcome:
    ok: bool
    code: str = ""
    message: str = ""

    def raise_if_failed(self):
        if not self.ok:
            raise ValidationError(self.message)


def _log(
    code: str,
    message: str,
    *,
    employee=None,
    attendance=None,
    source: str = "web",
):
    try:
        from attendance.models import AttendanceValidationLog

        AttendanceValidationLog.objects.create(
            code=code,
            message=message,
            employee=employee,
            attendance=attendance,
            source=source,
        )
    except Exception:
        # Never break punch flow because logging failed.
        pass


def validate_employee_for_punch(employee, *, source: str = "web") -> ValidationOutcome:
    """Reject missing, inactive, or incomplete employee records."""
    if employee is None:
        outcome = ValidationOutcome(
            False, "invalid_employee", str(_("Employee record is required."))
        )
        _log(outcome.code, outcome.message, source=source)
        return outcome
    if not getattr(employee, "is_active", True):
        outcome = ValidationOutcome(
            False,
            "inactive_employee",
            str(_("Inactive employees cannot punch attendance.")),
        )
        _log(outcome.code, outcome.message, employee=employee, source=source)
        return outcome
    work_info = getattr(employee, "employee_work_info", None)
    if work_info is None:
        outcome = ValidationOutcome(
            False,
            "missing_work_info",
            str(_("Employee work information is incomplete.")),
        )
        _log(outcome.code, outcome.message, employee=employee, source=source)
        return outcome
    return ValidationOutcome(True)


def validate_required_punch_fields(
    *,
    employee,
    attendance_date,
    clock_in=None,
    clock_out=None,
    require_in: bool = True,
    require_out: bool = False,
    source: str = "form",
) -> ValidationOutcome:
    """Ensure BRD-required fields are present for manual/HR entries."""
    missing = []
    if employee is None:
        missing.append("employee")
    if not attendance_date:
        missing.append("attendance_date")
    if require_in and not clock_in:
        missing.append("clock_in")
    if require_out and not clock_out:
        missing.append("clock_out")
    if missing:
        msg = str(_("Required fields missing: %(fields)s")) % {
            "fields": ", ".join(missing)
        }
        outcome = ValidationOutcome(False, "required_fields", msg)
        _log(outcome.code, outcome.message, employee=employee, source=source)
        return outcome
    return ValidationOutcome(True)


def _as_datetime(d: Optional[date], t: Optional[time]) -> Optional[datetime]:
    if d is None or t is None:
        return None
    if isinstance(t, datetime):
        return t
    return datetime.combine(d, t)


def validate_logout_after_login(
    clock_in_date,
    clock_in,
    clock_out_date,
    clock_out,
    *,
    employee=None,
    attendance=None,
    source: str = "web",
) -> ValidationOutcome:
    """Logout timestamp must be strictly after login timestamp."""
    start = _as_datetime(clock_in_date, clock_in)
    end = _as_datetime(clock_out_date, clock_out)
    if start is None:
        outcome = ValidationOutcome(
            False,
            "logout_without_login",
            str(_("Logout is not allowed without a prior login.")),
        )
        _log(
            outcome.code,
            outcome.message,
            employee=employee,
            attendance=attendance,
            source=source,
        )
        return outcome
    if end is None:
        return ValidationOutcome(True)
    if end <= start:
        outcome = ValidationOutcome(
            False,
            "logout_before_login",
            str(_("Logout time must be after login time.")),
        )
        _log(
            outcome.code,
            outcome.message,
            employee=employee,
            attendance=attendance,
            source=source,
        )
        return outcome
    return ValidationOutcome(True)


def validate_no_duplicate_login(
    employee,
    attendance_date: date,
    *,
    source: str = "web",
) -> ValidationOutcome:
    """
    BRD TC-05 / BR-05: block a second login while already clocked in for the day.

    Uses employee.check_online() (open attendance without checkout).
    """
    if employee is None:
        return validate_employee_for_punch(None, source=source)
    checker = getattr(employee, "check_online", None)
    if callable(checker) and checker():
        outcome = ValidationOutcome(
            False,
            "duplicate_login",
            str(
                _(
                    "Duplicate login blocked: you are already logged in for today. "
                    "Please logout first."
                )
            ),
        )
        _log(outcome.code, outcome.message, employee=employee, source=source)
        return outcome

    # Also reject a second open activity on the same calendar day.
    # Previous-day open Logins are closed by day_rollover before clock-in.
    try:
        from attendance.models import AttendanceActivity

        open_same_day = AttendanceActivity.objects.filter(
            employee_id=employee,
            attendance_date=attendance_date,
            clock_out__isnull=True,
        ).exists()
        if open_same_day:
            outcome = ValidationOutcome(
                False,
                "duplicate_login",
                str(_("Duplicate login blocked for this attendance date.")),
            )
            _log(outcome.code, outcome.message, employee=employee, source=source)
            return outcome
    except Exception:
        pass
    return ValidationOutcome(True)


def validate_clock_in(employee, attendance_date: date, *, source: str = "web"):
    """Combined pre-check for login punch."""
    emp = validate_employee_for_punch(employee, source=source)
    if not emp.ok:
        return emp
    return validate_no_duplicate_login(employee, attendance_date, source=source)


def validate_clock_out(employee, *, source: str = "web"):
    """Combined pre-check for logout punch."""
    emp = validate_employee_for_punch(employee, source=source)
    if not emp.ok:
        return emp
    checker = getattr(employee, "check_online", None)
    if callable(checker) and not checker():
        outcome = ValidationOutcome(
            False,
            "logout_without_login",
            str(_("Logout is not allowed without a prior login.")),
        )
        _log(outcome.code, outcome.message, employee=employee, source=source)
        return outcome
    return ValidationOutcome(True)


def validate_attendance_record(attendance, *, source: str = "form") -> ValidationOutcome:
    """Validate a saved/edited Attendance row (HR corrections)."""
    emp = validate_employee_for_punch(attendance.employee_id, source=source)
    if not emp.ok:
        return emp
    req = validate_required_punch_fields(
        employee=attendance.employee_id,
        attendance_date=attendance.attendance_date,
        clock_in=attendance.attendance_clock_in,
        clock_out=attendance.attendance_clock_out,
        require_in=True,
        require_out=False,
        source=source,
    )
    if not req.ok:
        return req
    if attendance.attendance_clock_out:
        return validate_logout_after_login(
            attendance.attendance_clock_in_date or attendance.attendance_date,
            attendance.attendance_clock_in,
            attendance.attendance_clock_out_date or attendance.attendance_date,
            attendance.attendance_clock_out,
            employee=attendance.employee_id,
            attendance=attendance,
            source=source,
        )
    return ValidationOutcome(True)
