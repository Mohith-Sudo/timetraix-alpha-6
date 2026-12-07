"""
Alpha (Vinayak) – report / dashboard data feeds.

Thin wrappers over existing Horilla summary + dashboard builders so daily,
monthly and HR dashboard totals come from one documented entry point.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Dict, Iterable, Optional

from django.db.models import QuerySet
from django.utils import timezone

from employee.models import Employee


def timetraix_active_employees(company=None) -> QuerySet:
    """Pilot employee master used by reports (active only)."""
    qs = Employee.objects.filter(is_active=True)
    if company is not None:
        qs = qs.filter(employee_work_info__company_id=company)
    return qs.distinct()


def timetraix_daily_feed(
    from_date: date,
    to_date: date,
    employee_qs: Optional[QuerySet] = None,
) -> list:
    """Daily attendance rows for BR-12 style reports."""
    from attendance.views.summary import build_daily_rows

    employees = employee_qs if employee_qs is not None else timetraix_active_employees()
    return build_daily_rows(employees, from_date, to_date)


def timetraix_monthly_feed(
    from_date: date,
    to_date: date,
    employee_qs: Optional[QuerySet] = None,
) -> Dict[str, Any]:
    """Monthly summary for BR-13 style reports."""
    from attendance.views.summary import build_monthly_summary

    employees = employee_qs if employee_qs is not None else timetraix_active_employees()
    return build_monthly_summary(from_date, to_date, employees)


def timetraix_hr_dashboard_snapshot(request=None, day: Optional[date] = None) -> Dict[str, Any]:
    """
    Compact HR dashboard payload (present / expected / anomalies).

    When called inside a request, reuses attendance.dashboard KPI builder.
    """
    day = day or timezone.localdate()
    payload: Dict[str, Any] = {
        "date": day.isoformat(),
        "employee_count": timetraix_active_employees().count(),
    }
    if request is not None:
        try:
            from attendance.dashboard import attendance_kpi_data

            kpi = attendance_kpi_data(request)
            # JsonResponse or dict depending on Horilla version
            if hasattr(kpi, "content"):
                import json

                payload["kpi"] = json.loads(kpi.content.decode("utf-8"))
            elif isinstance(kpi, dict):
                payload["kpi"] = kpi
        except Exception as exc:
            payload["kpi_error"] = str(exc)

    payload["anomalies"] = timetraix_attendance_anomalies(day)
    return payload


def timetraix_attendance_anomalies(day: Optional[date] = None) -> Dict[str, Any]:
    """Exception lists used by daily exception / HR review views."""
    from attendance.models import Attendance, AttendanceValidationLog

    day = day or timezone.localdate()
    pending_logout = Attendance.objects.filter(
        attendance_date=day,
        attendance_clock_in__isnull=False,
        attendance_clock_out__isnull=True,
    ).count()
    # Yellapa BR-08 flag (may include auto punch-out cases that already have logout).
    missed_logout_flagged = Attendance.objects.filter(
        attendance_date=day,
        is_missed_logout=True,
    ).count()
    validation_hits = AttendanceValidationLog.objects.filter(
        created_at__date=day
    ).count()
    return {
        "pending_logout": pending_logout,
        "missed_logout_flagged": missed_logout_flagged,
        "validation_log_count": validation_hits,
        "date": day.isoformat(),
    }


def timetraix_late_and_duration(attendance) -> Dict[str, Any]:
    """
    Yellapa helpers for daily report columns (BR-06 / BR-07).

    late_minutes uses shift start + grace; wall_clock_hhmm is first→last login.
    """
    from attendance.methods.attendance_rules import (
        first_last_worked_hhmm,
        grace_seconds_for_shift,
        late_minutes,
    )

    grace = grace_seconds_for_shift(getattr(attendance, "shift_id", None))
    return {
        "late_minutes": late_minutes(attendance, grace_seconds=grace),
        "wall_clock_hhmm": first_last_worked_hhmm(attendance),
        "is_missed_logout": bool(getattr(attendance, "is_missed_logout", False)),
    }


def timetraix_month_bounds(day: Optional[date] = None) -> tuple[date, date]:
    day = day or timezone.localdate()
    start = day.replace(day=1)
    if start.month == 12:
        end = start.replace(year=start.year + 1, month=1, day=1) - timedelta(days=1)
    else:
        end = start.replace(month=start.month + 1, day=1) - timedelta(days=1)
    return start, min(end, day)
