"""
Alpha fixed shift policy (9:00–18:00).

BRD baseline: standard working window 9:00 AM – 6:00 PM, expected login 9:00.
Pilot grace is 30 minutes (OD-01): punch until 09:30 is on time; after 09:30
is late and triggers the late-arrival email. Early-out remains before 18:00
(no clock-out grace).

Call ``ensure_timetraix_shift_policy()`` from seed / ensure command / clock-in.
"""

from __future__ import annotations

from datetime import time

from django.db import transaction

TIMETRAIX_SHIFT_NAME = "Alpha Standard"
TIMETRAIX_START = time(9, 0)
TIMETRAIX_END = time(18, 0)
TIMETRAIX_MIN_HOUR = "09:00"
TIMETRAIX_WEEKDAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
)
# Missed-logout HR deadline defaults to shift end (OD-03 pilot default).
TIMETRAIX_MISSED_LOGOUT_DEADLINE = time(18, 0)
# 30-minute login grace → late only after 09:30.
TIMETRAIX_GRACE_ALLOWED_TIME = "00:30:00"
TIMETRAIX_GRACE_SECONDS = 30 * 60
TIMETRAIX_HR_EMAIL = "hr@viproveinfotech.in"


def get_timetraix_shift():
    """Return the Alpha Standard shift, or None if not created yet."""
    from base.models import EmployeeShift

    return EmployeeShift.objects.filter(employee_shift=TIMETRAIX_SHIFT_NAME).first()


def is_timetraix_shift(shift) -> bool:
    return bool(
        shift is not None
        and getattr(shift, "employee_shift", None) == TIMETRAIX_SHIFT_NAME
    )


@transaction.atomic
def ensure_timetraix_shift_policy(*, assign_employees: bool = True) -> dict:
    """
    Create/repair Alpha Standard shift (Mon–Fri 09:00–18:00), enable
    late/early tracking, set missed-logout deadline, and assign shift to
    pilot / unassigned employees.
    """
    from attendance.models import Attendance, AttendanceAlertSetting, AttendanceGeneralSetting
    from base.models import (
        EmployeeShift,
        EmployeeShiftDay,
        EmployeeShiftSchedule,
        TrackLateComeEarlyOut,
    )
    from employee.models import Employee, EmployeeWorkInformation

    from attendance.models import GraceTime

    summary = {
        "shift_id": None,
        "grace_id": None,
        "schedules": 0,
        "employees_assigned": 0,
        "attendances_backfilled": 0,
        "alert_setting": False,
        "tracking_enabled": False,
        "check_in_enabled": False,
    }

    # 30-min grace for clock-in only (09:00–09:30 on time). No clock-out grace.
    grace = GraceTime.objects.filter(
        allowed_time=TIMETRAIX_GRACE_ALLOWED_TIME, is_default=False
    ).first()
    if grace is None:
        grace = GraceTime(
            allowed_time=TIMETRAIX_GRACE_ALLOWED_TIME,
            allowed_time_in_secs=TIMETRAIX_GRACE_SECONDS,
            allowed_clock_in=True,
            allowed_clock_out=False,
            is_default=False,
            is_active=True,
        )
        grace.save()
    else:
        grace.allowed_time = TIMETRAIX_GRACE_ALLOWED_TIME
        grace.allowed_time_in_secs = TIMETRAIX_GRACE_SECONDS
        grace.allowed_clock_in = True
        grace.allowed_clock_out = False
        grace.is_active = True
        grace.save()
    summary["grace_id"] = grace.pk

    shift, _ = EmployeeShift.objects.get_or_create(
        employee_shift=TIMETRAIX_SHIFT_NAME,
        defaults={
            "weekly_full_time": "45:00",
            "full_time": "195:00",
            "grace_time_id": grace,
        },
    )
    # Keep name/hours/grace stable even if someone edited the row.
    changed = False
    if shift.weekly_full_time != "45:00":
        shift.weekly_full_time = "45:00"
        changed = True
    if shift.full_time != "195:00":
        shift.full_time = "195:00"
        changed = True
    if getattr(shift, "grace_time_id_id", None) != grace.pk:
        shift.grace_time_id = grace
        changed = True
    if changed:
        shift.save()
    summary["shift_id"] = shift.pk

    for day_name in TIMETRAIX_WEEKDAYS:
        day, _ = EmployeeShiftDay.objects.get_or_create(day=day_name)
        schedule, created = EmployeeShiftSchedule.objects.get_or_create(
            shift_id=shift,
            day=day,
            defaults={
                "start_time": TIMETRAIX_START,
                "end_time": TIMETRAIX_END,
                "minimum_working_hour": TIMETRAIX_MIN_HOUR,
                "is_night_shift": False,
                "is_auto_punch_out_enabled": False,
            },
        )
        if not created:
            updates = []
            if schedule.start_time != TIMETRAIX_START:
                schedule.start_time = TIMETRAIX_START
                updates.append("start_time")
            if schedule.end_time != TIMETRAIX_END:
                schedule.end_time = TIMETRAIX_END
                updates.append("end_time")
            if schedule.minimum_working_hour != TIMETRAIX_MIN_HOUR:
                schedule.minimum_working_hour = TIMETRAIX_MIN_HOUR
                updates.append("minimum_working_hour")
            if schedule.is_night_shift:
                schedule.is_night_shift = False
                updates.append("is_night_shift")
            if schedule.is_auto_punch_out_enabled:
                schedule.is_auto_punch_out_enabled = False
                updates.append("is_auto_punch_out_enabled")
            if updates:
                schedule.save(update_fields=updates)
        summary["schedules"] += 1

    # Late / early tracking must be on for Horilla to create exception rows.
    tracking, _ = TrackLateComeEarlyOut.objects.get_or_create(
        company_id=None, defaults={"is_enable": True}
    )
    if not tracking.is_enable:
        tracking.is_enable = True
        tracking.save(update_fields=["is_enable"])
    summary["tracking_enabled"] = True

    for company in (None,):
        generals = list(
            AttendanceGeneralSetting.objects.filter(company_id=company).order_by("id")
        )
        if generals:
            general = generals[0]
            # Collapse accidental duplicates so get_or_create never raises.
            for extra in generals[1:]:
                extra.delete()
            created = False
        else:
            general = AttendanceGeneralSetting.objects.create(
                company_id=company, enable_check_in=True
            )
            created = True
        if not general.enable_check_in:
            general.enable_check_in = True
            general.save(update_fields=["enable_check_in"])
    summary["check_in_enabled"] = True

    alert, _ = AttendanceAlertSetting.objects.get_or_create(
        company_id=None,
        defaults={
            "hr_recipient_emails": TIMETRAIX_HR_EMAIL,
            "notify_login": True,
            "notify_logout": True,
            "notify_late": True,
            "notify_pending_logout": True,
            "missed_logout_deadline": TIMETRAIX_MISSED_LOGOUT_DEADLINE,
            "is_active": True,
        },
    )
    alert_changed = False
    if alert.missed_logout_deadline is None:
        alert.missed_logout_deadline = TIMETRAIX_MISSED_LOGOUT_DEADLINE
        alert_changed = True
    if not alert.notify_login:
        alert.notify_login = True
        alert_changed = True
    if not alert.notify_logout:
        alert.notify_logout = True
        alert_changed = True
    if not alert.notify_late:
        alert.notify_late = True
        alert_changed = True
    if not alert.notify_pending_logout:
        alert.notify_pending_logout = True
        alert_changed = True
    if not alert.is_active:
        alert.is_active = True
        alert_changed = True
    recipients = {
        part.strip().lower()
        for part in (alert.hr_recipient_emails or "").replace(";", ",").split(",")
        if part.strip() and part.strip().lower() != "akshatha.003@gmail.com"
    }
    if TIMETRAIX_HR_EMAIL.lower() not in recipients or "akshatha.003@gmail.com" in (alert.hr_recipient_emails or "").lower():
        recipients.add(TIMETRAIX_HR_EMAIL.lower())
        alert.hr_recipient_emails = ", ".join(sorted(recipients))
        alert_changed = True
    if alert_changed:
        alert.save()
    summary["alert_setting"] = True

    if assign_employees:
        work_qs = EmployeeWorkInformation.objects.select_related("employee_id").filter(
            employee_id__isnull=False
        )
        # Prefer Alpha pilot badges; also fix anyone with no shift.
        for info in work_qs.iterator():
            emp = info.employee_id
            badge = (getattr(emp, "badge_id", None) or "").upper()
            needs = info.shift_id_id is None or badge.startswith("TTX")
            if not needs:
                continue
            if info.shift_id_id == shift.pk:
                continue
            info.shift_id = shift
            info.save(update_fields=["shift_id"])
            summary["employees_assigned"] += 1

        # Backfill attendance rows that punched with Shift = None.
        open_none = Attendance.objects.filter(shift_id__isnull=True)
        updated = open_none.update(shift_id=shift)
        summary["attendances_backfilled"] = updated

    return summary


def resolve_employee_shift(employee, *, assign_if_missing: bool = True):
    """
    Return the employee's shift, forcing Alpha Standard when missing
    (or when the employee is a TTX pilot badge).
    """
    if employee is None:
        return None

    ensure_timetraix_shift_policy(assign_employees=False)
    shift = get_timetraix_shift()
    work_info = getattr(employee, "employee_work_info", None)
    if work_info is None:
        return shift

    badge = (getattr(employee, "badge_id", None) or "").upper()
    force = work_info.shift_id_id is None or badge.startswith("TTX")
    if force and shift is not None and work_info.shift_id_id != shift.pk:
        if assign_if_missing:
            work_info.shift_id = shift
            work_info.save(update_fields=["shift_id"])
        return shift
    return work_info.shift_id or shift


def lock_shift_on_work_info_form(form) -> None:
    """Disable shift field and pin Alpha Standard on employee work-info forms."""
    if "shift_id" not in form.fields:
        return
    ensure_timetraix_shift_policy(assign_employees=False)
    shift = get_timetraix_shift()
    if shift is None:
        return
    field = form.fields["shift_id"]
    field.initial = shift.pk
    field.disabled = True
    field.help_text = (
        "Alpha pilot shift is fixed at 09:00–18:00 (Mon–Fri) and cannot be changed."
    )
    # Disabled fields are not posted; keep the locked value on the instance.
    if getattr(form, "instance", None) is not None:
        form.instance.shift_id = shift


def enforce_timetraix_schedule_times(schedule) -> bool:
    """
    If this schedule belongs to Alpha Standard, force 09:00–18:00.
    Returns True when the schedule was corrected.
    """
    if schedule is None or not is_timetraix_shift(getattr(schedule, "shift_id", None)):
        return False
    changed = False
    if schedule.start_time != TIMETRAIX_START:
        schedule.start_time = TIMETRAIX_START
        changed = True
    if schedule.end_time != TIMETRAIX_END:
        schedule.end_time = TIMETRAIX_END
        changed = True
    if schedule.minimum_working_hour != TIMETRAIX_MIN_HOUR:
        schedule.minimum_working_hour = TIMETRAIX_MIN_HOUR
        changed = True
    if schedule.is_night_shift:
        schedule.is_night_shift = False
        changed = True
    return changed
