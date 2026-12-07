"""
Missed / pending logout detection (Alpha BR-08).

Pure predicate used by attendance_rules.mark_pending_missed_logouts and
scheduler jobs. An attendance is a missed logout when there is a check-in,
no check-out, and the current time is at or past shift end + grace.
"""

from datetime import timedelta

from django.utils import timezone


def is_missed_logout(
    attendance,
    shift_end_datetime,
    grace_seconds=0,
    current_datetime=None,
):
    """
    Check whether an employee has missed logout / is pending logout.

    Args:
        attendance: Attendance instance with clock-in/out fields.
        shift_end_datetime: Aware datetime for that day's shift end, or None.
            When None, any open check-in is treated as pending (deadline unknown).
        grace_seconds: Extra seconds after shift end before flagging (OD-03).
        current_datetime: Optional override for tests / scheduled runs.
    """

    # Check whether employee has checked in
    if not attendance.attendance_clock_in:
        return False

    # Check whether employee has already checked out
    if attendance.attendance_clock_out:
        return False

    # Shift end time must be available
    if not shift_end_datetime:
        return True

    # Get current time
    current_datetime = current_datetime or timezone.now()

    # Calculate allowed checkout deadline
    deadline = shift_end_datetime + timedelta(seconds=max(0, grace_seconds))

    # Check whether the deadline has passed
    return current_datetime >= deadline
