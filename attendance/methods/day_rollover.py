"""
Fresh-day attendance rollover for the navbar stopwatch.

When a new calendar day starts:
  - any open Login from a previous day is closed at 23:59:59 that day
  - today's stopwatch starts at 00:00:00 (no carry-over of yesterday's total)
"""

from datetime import date, datetime, time


def close_stale_open_punches(employee, today=None):
    """
    Close open Login activities whose attendance_date is before today.

    Returns True if at least one punch was closed.
    """
    if employee is None:
        return False

    from attendance.models import Attendance, AttendanceActivity
    from attendance.methods.utils import activity_datetime, format_time

    today = today or date.today()
    closed_any = False

    while True:
        open_act = (
            AttendanceActivity.objects.filter(
                employee_id=employee,
                clock_out__isnull=True,
                attendance_date__lt=today,
            )
            .order_by("attendance_date", "id")
            .first()
        )
        if open_act is None:
            break

        day = open_act.attendance_date
        out_time = time(23, 59, 59)
        out_dt = datetime.combine(day, out_time)
        open_act.clock_out = out_time
        open_act.clock_out_date = day
        open_act.out_datetime = out_dt
        open_act.save(
            update_fields=["clock_out", "clock_out_date", "out_datetime"]
        )

        day_acts = AttendanceActivity.objects.filter(
            employee_id=employee, attendance_date=day
        ).order_by("id")
        duration = 0
        for activity in day_acts:
            in_dt, out_dt_act = activity_datetime(activity)
            if in_dt is None or out_dt_act is None:
                continue
            diff = out_dt_act - in_dt
            duration += int(diff.total_seconds())

        attendance = (
            Attendance.objects.filter(employee_id=employee, attendance_date=day)
            .order_by("-id")
            .first()
        )
        if attendance is not None:
            attendance.attendance_clock_out = out_time
            attendance.attendance_clock_out_date = day
            attendance.attendance_worked_hour = format_time(duration)
            attendance.at_work_second = duration
            try:
                from attendance.methods.utils import overtime_calculation
                from attendance.views.views import attendance_validate

                attendance.attendance_overtime = overtime_calculation(attendance)
                attendance.attendance_validated = attendance_validate(attendance)
            except Exception:
                pass
            attendance.save()

        closed_any = True

    return closed_any
