"""
Alpha attendance business rules (Yellapa / backend logic).

Integrated into Vinayak main folder alongside:
- Vinayak ``timetraix_validation`` (BR-04/05 punch gates — keep using those in views)
- Mohith ``timetraix_notify`` (email + OD-03 deadline)

This module supplies calculation helpers and the ``is_missed_logout`` flag:
- BR-06 late-minute calculation for reports
- BR-07 first-login to last-logout working-time helper
- BR-08 pending / missed logout detection (see also missed_logout.py)

Punch denial helpers below are available for tests/tools; live web punches
continue to go through ``timetraix_validation``.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from attendance.methods.missed_logout import is_missed_logout
from attendance.methods.utils import format_time, strtime_seconds


def employee_is_active(employee) -> bool:
    """BR-04: only active employees may create attendance events."""
    return bool(employee is not None and getattr(employee, "is_active", False))


def has_open_clock_in(employee) -> bool:
    """
    True when the employee has an open check-in (no matching check-out yet).

    Looks across a short recent window (today + prior 6 days) so weekend /
    night-shift open punches are not silently ignored when ``date.today()``
    alone would miss them.
    """
    if employee is None:
        return False

    from datetime import date

    from attendance.models import AttendanceActivity

    today = date.today()
    window_start = today - timedelta(days=6)
    return AttendanceActivity.objects.filter(
        employee_id=employee,
        attendance_date__gte=window_start,
        attendance_date__lte=today,
        clock_out__isnull=True,
    ).exists()


def punch_denied_reason(employee, event: str = "clock_in"):
    """
    Return a user-facing denial reason, or None if the punch is allowed.

    event: "clock_in" | "clock_out"
    """
    if employee is None:
        return _(
            "Check-In Unavailable: Your employee profile or work information is incomplete."
        )

    if not employee_is_active(employee):
        return _(
            "Attendance Restricted: Inactive employees cannot record attendance."
        )

    if event == "clock_in" and has_open_clock_in(employee):
        return _(
            "Invalid sequence: You are already checked in. Check out before checking in again."
        )

    if event == "clock_out" and not has_open_clock_in(employee):
        return _(
            "Invalid sequence: No open check-in found. Check in before checking out."
        )

    return None


def grace_seconds_for_shift(shift) -> int:
    """
    Grace seconds used for late / missed-logout thresholds.

    Provisional until HR confirms OD-01 / OD-03. Prefers shift grace, then default.
    """
    from attendance.models import GraceTime

    if shift and getattr(shift, "grace_time_id", None):
        grace = shift.grace_time_id
        if grace and grace.is_active:
            return int(grace.allowed_time_in_secs or 0)

    default_grace = GraceTime.objects.filter(is_default=True, is_active=True).first()
    if default_grace:
        return int(default_grace.allowed_time_in_secs or 0)
    return 0


def resolve_shift_end_datetime(attendance):
    """
    Build an aware datetime for the attendance day's shift end.

    Returns None when schedule times are missing (caller may treat as pending).
    """
    if attendance is None or not attendance.attendance_date:
        return None

    schedule = None
    shift = attendance.shift_id
    day = attendance.attendance_day
    if shift and day:
        schedule = day.day_schedule.filter(shift_id=shift).first()

    if schedule is None and shift:
        # Fall back to any schedule on the weekday name of attendance_date.
        from base.models import EmployeeShiftDay

        day_name = attendance.attendance_date.strftime("%A").lower()
        day = EmployeeShiftDay.objects.filter(day=day_name).first()
        if day:
            schedule = day.day_schedule.filter(shift_id=shift).first()

    if schedule is None or not schedule.end_time:
        return None

    end_date = attendance.attendance_date
    if (
        schedule.is_night_shift
        or (
            schedule.start_time
            and schedule.end_time
            and schedule.start_time > schedule.end_time
        )
    ):
        end_date = attendance.attendance_date + timedelta(days=1)

    naive = datetime.combine(end_date, schedule.end_time)
    if timezone.is_naive(naive):
        return timezone.make_aware(naive, timezone.get_current_timezone())
    return naive


def late_minutes(
    attendance,
    shift_start_time=None,
    grace_seconds: int = 0,
) -> int:
    """
    BR-06: late minutes after expected login + grace.

    Returns 0 when on time / missing inputs. Does not mutate attendance.
    """
    if attendance is None or not attendance.attendance_clock_in:
        return 0

    start = shift_start_time
    if start is None and attendance.shift_id and attendance.attendance_day:
        schedule = attendance.attendance_day.day_schedule.filter(
            shift_id=attendance.shift_id
        ).first()
        if schedule:
            start = schedule.start_time

    if start is None:
        return 0

    clock_in = attendance.attendance_clock_in
    if hasattr(clock_in, "hour"):
        in_sec = clock_in.hour * 3600 + clock_in.minute * 60 + clock_in.second
    else:
        in_sec = strtime_seconds(str(clock_in)[:5])

    start_sec = start.hour * 3600 + start.minute * 60 + getattr(start, "second", 0)
    allowed = start_sec + max(0, int(grace_seconds or 0))
    late_sec = in_sec - allowed
    if late_sec <= 0:
        return 0
    return late_sec // 60


def first_last_worked_seconds(attendance):
    """
    BR-07 helper: wall-clock seconds from first check-in to last check-out.

    Horilla stores activity-sum hours in attendance_worked_hour (breaks via
    clock-out/in). This helper is the BRD first→last duration for reports;
    break deduction remains provisional until OD-02 is approved.
    """
    if (
        attendance is None
        or not attendance.attendance_clock_in
        or not attendance.attendance_clock_out
        or not attendance.attendance_clock_in_date
        or not attendance.attendance_clock_out_date
    ):
        return None

    clock_in = attendance.attendance_clock_in
    clock_out = attendance.attendance_clock_out
    if isinstance(clock_in, str):
        clock_in = datetime.strptime(clock_in, "%H:%M:%S").time()
    if isinstance(clock_out, str):
        clock_out = datetime.strptime(clock_out, "%H:%M:%S").time()

    start = datetime.combine(attendance.attendance_clock_in_date, clock_in)
    end = datetime.combine(attendance.attendance_clock_out_date, clock_out)
    seconds = int((end - start).total_seconds())
    return max(0, seconds)


def first_last_worked_hhmm(attendance) -> str | None:
    """BR-07 helper formatted as HH:MM, or None if incomplete."""
    seconds = first_last_worked_seconds(attendance)
    if seconds is None:
        return None
    return format_time(seconds)


def _hr_missed_logout_deadline_datetime(attendance, current_datetime):
    """
    Prefer Mohith AttendanceAlertSetting.missed_logout_deadline (OD-03).

    Returns an aware datetime on the attendance date, or None if not configured.
    """
    from attendance.models import AttendanceAlertSetting

    if attendance is None or not attendance.attendance_date:
        return None

    company = None
    employee = attendance.employee_id
    if employee is not None:
        work_info = getattr(employee, "employee_work_info", None)
        if work_info is not None:
            company = getattr(work_info, "company_id", None)

    setting = None
    if company is not None:
        setting = (
            AttendanceAlertSetting.objects.filter(is_active=True, company_id=company)
            .order_by("id")
            .first()
        )
    if setting is None:
        setting = (
            AttendanceAlertSetting.objects.filter(
                is_active=True, company_id__isnull=True
            )
            .order_by("id")
            .first()
        )
    if setting is None or setting.missed_logout_deadline is None:
        return None

    naive = datetime.combine(
        attendance.attendance_date, setting.missed_logout_deadline
    )
    if timezone.is_naive(naive):
        return timezone.make_aware(naive, timezone.get_current_timezone())
    return naive


def mark_pending_missed_logouts(current_datetime=None):
    """
    BR-08: flag open attendances as missed logout.

    Deadline order:
    1. Mohith OD-03 ``AttendanceAlertSetting.missed_logout_deadline`` when set
    2. Else shift end + shift/default grace

    Does not auto clock-out or send mail (Mohith ``scan_pending_logouts`` does
    mail). Only sets ``is_missed_logout`` for reports / UI / notify bridge.
    """
    from attendance.models import Attendance

    current_datetime = current_datetime or timezone.now()
    if timezone.is_naive(current_datetime):
        current_datetime = timezone.make_aware(
            current_datetime, timezone.get_current_timezone()
        )

    open_rows = (
        Attendance.objects.filter(
            attendance_clock_in__isnull=False,
            attendance_clock_out__isnull=True,
            is_missed_logout=False,
        )
        .select_related(
            "shift_id",
            "attendance_day",
            "employee_id",
            "employee_id__employee_work_info",
        )
        .iterator()
    )

    marked = []
    for attendance in open_rows:
        if attendance.employee_id and not attendance.employee_id.is_active:
            continue

        deadline = _hr_missed_logout_deadline_datetime(attendance, current_datetime)
        grace = 0
        if deadline is None:
            deadline = resolve_shift_end_datetime(attendance)
            grace = grace_seconds_for_shift(attendance.shift_id)
        # Without HR deadline or shift end, do not invent a flag.
        if deadline is None:
            continue

        if is_missed_logout(
            attendance,
            shift_end_datetime=deadline,
            grace_seconds=grace,
            current_datetime=current_datetime,
        ):
            attendance.is_missed_logout = True
            attendance.save(update_fields=["is_missed_logout"])
            marked.append(attendance.pk)
    return marked
