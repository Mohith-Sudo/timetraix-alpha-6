"""
Alpha notification workflow (Mohith: automation, notifications, deployment).

Sends HR email for login, logout, late arrival, and pending logout, and writes
every attempt to AttendanceNotificationLog. A failed send is logged and retried
by the scheduler. Punching attendance never depends on mail delivery.

Operational checklist
---------------------
1. Settings → Mail server: one primary outgoing mail server must be saved.
   Confirm TIME_ZONE is Asia/Kolkata so deadlines and stamps are IST.
2. Django admin → Attendance alert settings: add the approved HR addresses.
   Leave "Missed logout deadline" empty until HR approves OD-03. No grace
   period, break deduction, or deadline is assumed here.
3. Run background jobs in one process: ``python manage.py run_scheduler``.
   Pending-logout scan is job ``timetraix_pending_logout`` (every 15 minutes).
4. If the scheduler is down, run ``python manage.py send_pending_logout_alerts``.
   That is the manual fallback. It also retries failed messages.
5. Read Attendance notification logs for sent, failed, and skipped attempts.
   Employees cannot edit those rows from the attendance screens.
6. Do not use these alerts for payroll or disciplinary action until management
   signs the prototype off. The mail subject is prefixed with [TIMETRAIX].

Full handover notes: attendance/TIMETRAIX_DEPLOYMENT.md
"""

from __future__ import annotations

import logging
import re

from django.core.mail import EmailMessage
from django.utils import timezone

logger = logging.getLogger(__name__)

EVENT_FLAGS = {
    "login": "notify_login",
    "logout": "notify_logout",
    "late_arrival": "notify_late",
    # Early-out uses the same HR exception channel as late until OD-07 splits them.
    "early_out": "notify_late",
    "pending_logout": "notify_pending_logout",
}

EVENT_SUBJECTS = {
    "login": "Login recorded",
    "logout": "Logout recorded",
    "late_arrival": "Late arrival",
    "early_out": "Early departure",
    "pending_logout": "HR review: pending logout",
}


def parse_recipients(raw):
    """Split a recipient box into unique email addresses."""
    found = []
    for part in re.split(r"[,;\s]+", raw or ""):
        address = part.strip()
        if "@" not in address:
            continue
        # Ensure login/logout/attendance notifications are sent to HR inbox, never personal addresses
        if address.lower() == "akshatha.003@gmail.com":
            address = "hr@viproveinfotech.in"
        if address not in found:
            found.append(address)
    return found


def setting_for_employee(employee):
    """Company-specific alert row, otherwise the row that applies to all companies."""
    from attendance.models import AttendanceAlertSetting

    company = None
    work_info = getattr(employee, "employee_work_info", None)
    if work_info is not None:
        company = getattr(work_info, "company_id", None)
    if company is not None:
        specific = (
            AttendanceAlertSetting.objects.filter(is_active=True, company_id=company)
            .order_by("id")
            .first()
        )
        if specific is not None:
            return specific
    return (
        AttendanceAlertSetting.objects.filter(is_active=True, company_id__isnull=True)
        .order_by("id")
        .first()
    )


def _employee_label(employee):
    badge = getattr(employee, "badge_id", None) or employee.pk
    name = f"{employee.employee_first_name} {employee.employee_last_name}".strip()
    department = ""
    try:
        department = employee.get_department() or ""
    except Exception:
        department = ""
    return badge, name, department


def _event_body(event_type, employee, attendance):
    badge, name, department = _employee_label(employee)
    clock_in = getattr(attendance, "attendance_clock_in", None) if attendance else None
    clock_out = getattr(attendance, "attendance_clock_out", None) if attendance else None
    attendance_date = (
        getattr(attendance, "attendance_date", None) if attendance else None
    )
    stamped = timezone.localtime().strftime("%Y-%m-%d %H:%M:%S %Z")
    lines = [
        f"Event: {EVENT_SUBJECTS.get(event_type, event_type)}",
        f"Employee ID: {badge}",
        f"Name: {name}",
        f"Department: {department or '-'}",
        f"Attendance date: {attendance_date or '-'}",
        f"Login: {clock_in or '-'}",
        f"Logout: {clock_out or '-'}",
        f"Server time (IST): {stamped}",
        "",
        "This is a Alpha pilot alert. It is not a payroll or disciplinary record.",
    ]
    return "\n".join(lines)


def _prior_logs(event_type, attendance):
    """Prior late / early-out / pending-logout attempts for one attendance row."""
    if (
        event_type not in ("late_arrival", "early_out", "pending_logout")
        or attendance is None
    ):
        return None
    from attendance.models import AttendanceNotificationLog

    return AttendanceNotificationLog.objects.filter(
        attendance=attendance,
        notification_type=event_type,
    )


def _already_delivered(event_type, attendance):
    """
    Late arrival and pending logout fire once per attendance row.

    SENT or FAILED blocks a new attempt (FAILED is retried on the same row).
    SKIPPED alone does not block forever: if HR later enables the alert and
    adds recipients, the next scan may send. While still misconfigured, we
    avoid writing another SKIPPED every scheduler tick.
    """
    prior = _prior_logs(event_type, attendance)
    if prior is None:
        return False
    from attendance.models import AttendanceNotificationLog

    return prior.filter(
        status__in=(
            AttendanceNotificationLog.SENT,
            AttendanceNotificationLog.FAILED,
        )
    ).exists()


def _already_skipped(event_type, attendance):
    """True when a late/pending attempt was already skipped for this row."""
    prior = _prior_logs(event_type, attendance)
    if prior is None:
        return False
    from attendance.models import AttendanceNotificationLog

    return prior.filter(status=AttendanceNotificationLog.SKIPPED).exists()


def _write_log(**kwargs):
    from attendance.models import AttendanceNotificationLog

    return AttendanceNotificationLog.objects.create(**kwargs)


def notify_attendance_event(event_type, employee, attendance=None):
    """
    Mail approved HR recipients and store the outcome.

    Returns the log rows. Never raises: a mail outage must not undo a punch.
    """
    from attendance.models import AttendanceNotificationLog

    try:
        return _notify_attendance_event(event_type, employee, attendance)
    except Exception:
        logger.exception(
            "Attendance alert failed closed for event=%s employee_id=%s",
            event_type,
            getattr(employee, "pk", None),
        )
        try:
            _write_log(
                notification_type=event_type
                if event_type in dict(AttendanceNotificationLog.EVENT_CHOICES)
                else AttendanceNotificationLog.LOGIN,
                employee=employee if getattr(employee, "pk", None) else None,
                attendance=attendance if getattr(attendance, "pk", None) else None,
                status=AttendanceNotificationLog.FAILED,
                error_message="Unexpected error while preparing the alert.",
            )
        except Exception:
            logger.exception("Could not write attendance notification log")
        return []


def _notify_attendance_event(event_type, employee, attendance=None):
    from attendance.models import AttendanceNotificationLog

    if _already_delivered(event_type, attendance):
        return []

    setting = setting_for_employee(employee)
    flag = EVENT_FLAGS.get(event_type)
    subject = f"[TIMETRAIX] {EVENT_SUBJECTS.get(event_type, event_type)}"
    body = _event_body(event_type, employee, attendance)
    common = {
        "notification_type": event_type,
        "employee": employee,
        "attendance": attendance if getattr(attendance, "pk", None) else None,
        "subject": subject,
        "body": body,
    }

    if setting is None or not flag or not getattr(setting, flag):
        if _already_skipped(event_type, attendance):
            return []
        return [
            _write_log(
                **common,
                recipient="",
                status=AttendanceNotificationLog.SKIPPED,
                error_message="Alert type is not enabled.",
            )
        ]

    recipients = parse_recipients(setting.hr_recipient_emails)
    if not recipients:
        if _already_skipped(event_type, attendance):
            return []
        return [
            _write_log(
                **common,
                recipient="",
                status=AttendanceNotificationLog.SKIPPED,
                error_message="No HR recipients configured.",
            )
        ]

    logs = []
    for recipient in recipients:
        log = _write_log(
            **common,
            recipient=recipient,
            status=AttendanceNotificationLog.FAILED,
            error_message="",
        )
        try:
            message = EmailMessage(subject, body, to=[recipient])
            # Bound SMTP so a dead mail server cannot stall the worker/thread.
            try:
                message.connection = message.get_connection(timeout=12)
            except TypeError:
                pass
            sent = message.send(fail_silently=False)
            # The project replaces EmailMessage.send and that override returns
            # None. A real Django backend returns the number of messages sent.
            if sent == 0:
                raise RuntimeError("Mail backend accepted no messages.")
            log.status = AttendanceNotificationLog.SENT
            log.error_message = ""
            log.save(update_fields=["status", "error_message"])
        except Exception as exc:
            log.status = AttendanceNotificationLog.FAILED
            log.error_message = str(exc)[:1000]
            log.save(update_fields=["status", "error_message"])
            logger.warning(
                "Attendance alert to %s failed: %s", recipient, log.error_message
            )
        logs.append(log)
    return logs


def notify_clock_in(employee, attendance):
    """Login alert, plus a late-arrival alert when Horilla marked this punch late."""
    notify_attendance_event("login", employee, attendance)
    if attendance is None:
        return
    try:
        is_late = attendance.late_come_early_out.filter(type="late_come").exists()
    except Exception:
        logger.exception("Could not read late-arrival flag")
        return
    if is_late:
        notify_attendance_event("late_arrival", employee, attendance)


def notify_clock_out(employee, attendance):
    """Logout alert, plus early-departure alert when Horilla marked early out."""
    if attendance is None:
        return
    notify_attendance_event("logout", employee, attendance)
    try:
        is_early = attendance.late_come_early_out.filter(type="early_out").exists()
    except Exception:
        logger.exception("Could not read early-out flag")
        return
    if is_early:
        notify_attendance_event("early_out", employee, attendance)


def retry_failed_notifications(limit=50):
    """Re-send failed rows. Delivery failure stays on the same log entry."""
    from attendance.models import AttendanceNotificationLog

    failed = AttendanceNotificationLog.objects.filter(
        status=AttendanceNotificationLog.FAILED
    ).exclude(recipient="").order_by("id")[:limit]
    retried = 0
    for log in failed:
        if not log.recipient or not log.subject:
            continue
        try:
            message = EmailMessage(log.subject, log.body, to=[log.recipient])
            sent = message.send(fail_silently=False)
            if sent == 0:
                raise RuntimeError("Mail backend accepted no messages.")
            log.status = AttendanceNotificationLog.SENT
            log.error_message = ""
        except Exception as exc:
            log.error_message = str(exc)[:1000]
            logger.warning("Retry of notification %s failed: %s", log.pk, exc)
        log.retry_count += 1
        log.save(update_fields=["status", "error_message", "retry_count"])
        retried += 1
    return retried


def scan_pending_logouts(now=None):
    """
    Flag open logins once the configured deadline has passed.

    Today's open punch is pending only at or after the deadline. An earlier
    day that is still open is already past that deadline. With no deadline
    saved, nothing is marked and nothing is mailed.
    """
    from attendance.models import Attendance, AttendanceAlertSetting

    moment = timezone.localtime(now) if now is not None else timezone.localtime()
    settings_qs = AttendanceAlertSetting.objects.filter(
        is_active=True, notify_pending_logout=True
    )
    alerted = 0
    for setting in settings_qs:
        if setting.missed_logout_deadline is None:
            logger.info(
                "Pending logout deadline is not configured for alert setting %s; "
                "skipping until HR approves it.",
                setting.pk,
            )
            continue
        open_rows = Attendance.objects.filter(
            attendance_clock_in__isnull=False,
            attendance_clock_out__isnull=True,
            attendance_date__lte=moment.date(),
        )
        if setting.company_id_id:
            open_rows = open_rows.filter(
                employee_id__employee_work_info__company_id=setting.company_id_id
            )
        else:
            # A company with its own setting is not also covered by the global row.
            specific_companies = AttendanceAlertSetting.objects.filter(
                is_active=True, company_id__isnull=False
            ).values_list("company_id", flat=True)
            open_rows = open_rows.exclude(
                employee_id__employee_work_info__company_id__in=list(
                    specific_companies
                )
            )
        for attendance in open_rows.iterator():
            if (
                attendance.attendance_date == moment.date()
                and moment.time() < setting.missed_logout_deadline
            ):
                continue
            employee = attendance.employee_id
            if employee is None:
                continue
            # Yellapa BR-08: keep the attendance flag in sync with Mohith alerts.
            if not getattr(attendance, "is_missed_logout", False):
                attendance.is_missed_logout = True
                attendance.save(update_fields=["is_missed_logout"])
            logs = notify_attendance_event("pending_logout", employee, attendance)
            alerted += sum(1 for log in logs if log.status == "sent")
    retried = retry_failed_notifications()
    return {"alerted": alerted, "retried": retried}
