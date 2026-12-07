"""Alpha HR alerts: delivery log, failure, and pending-logout deadline."""

from datetime import datetime, time
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone

from attendance.models import (
    Attendance,
    AttendanceAlertSetting,
    AttendanceLateComeEarlyOut,
    AttendanceNotificationLog,
)
from attendance.tests.fixtures import HolidayFixtureMixin
from attendance.timetraix_notify import (
    notify_attendance_event,
    notify_clock_in,
    scan_pending_logouts,
)


class TimetraixNotifyTests(HolidayFixtureMixin, TestCase):
    def setUp(self):
        self.setting = AttendanceAlertSetting.objects.create(
            hr_recipient_emails="hr@viprove.test",
            missed_logout_deadline=time(18, 0),
        )
        today = timezone.localdate()
        self.attendance = Attendance.objects.create(
            employee_id=self.emp_a,
            attendance_date=today,
            attendance_clock_in=time(9, 15),
            shift_id=self.shift,
            work_type_id=self.work_type,
        )

    def _at(self, hour, minute):
        return timezone.make_aware(
            datetime.combine(timezone.localdate(), time(hour, minute)),
            timezone.get_current_timezone(),
        )

    @patch("attendance.timetraix_notify.EmailMessage")
    def test_login_alert_is_sent_and_logged(self, message_cls):
        message_cls.return_value.send.return_value = 1
        logs = notify_attendance_event("login", self.emp_a, self.attendance)
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0].status, AttendanceNotificationLog.SENT)
        self.assertEqual(logs[0].recipient, "hr@viprove.test")
        self.assertIn("[TIMETRAIX]", logs[0].subject)
        message_cls.return_value.send.assert_called_once()

    @patch("attendance.timetraix_notify.EmailMessage")
    def test_akshatha_recipient_redirected_to_hr_inbox(self, message_cls):
        self.setting.hr_recipient_emails = "akshatha.003@gmail.com"
        self.setting.save()
        message_cls.return_value.send.return_value = 1
        logs = notify_attendance_event("login", self.emp_a, self.attendance)
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0].status, AttendanceNotificationLog.SENT)
        self.assertEqual(logs[0].recipient, "hr@viproveinfotech.in")
        message_cls.return_value.send.assert_called_once()

    @patch("attendance.timetraix_notify.EmailMessage")
    def test_missing_recipients_are_skipped(self, message_cls):
        self.setting.hr_recipient_emails = ""
        self.setting.save()
        logs = notify_attendance_event("login", self.emp_a, self.attendance)
        self.assertEqual(logs[0].status, AttendanceNotificationLog.SKIPPED)
        message_cls.assert_not_called()

    @patch("attendance.timetraix_notify.EmailMessage")
    def test_mail_failure_is_logged_and_does_not_raise(self, message_cls):
        message_cls.return_value.send.side_effect = RuntimeError("smtp down")
        logs = notify_attendance_event("logout", self.emp_a, self.attendance)
        self.assertEqual(logs[0].status, AttendanceNotificationLog.FAILED)
        self.assertIn("smtp down", logs[0].error_message)

    @patch("attendance.timetraix_notify.EmailMessage")
    def test_failed_mail_is_retried_on_the_same_log(self, message_cls):
        message_cls.return_value.send.side_effect = [RuntimeError("smtp down"), 1]
        notify_attendance_event("logout", self.emp_a, self.attendance)
        from attendance.timetraix_notify import retry_failed_notifications

        retried = retry_failed_notifications()
        log = AttendanceNotificationLog.objects.get()
        self.assertEqual(retried, 1)
        self.assertEqual(log.status, AttendanceNotificationLog.SENT)
        self.assertEqual(log.retry_count, 1)

    @patch("attendance.timetraix_notify.EmailMessage")
    def test_pending_logout_waits_for_the_deadline(self, message_cls):
        message_cls.return_value.send.return_value = 1
        early = scan_pending_logouts(now=self._at(10, 0))
        self.assertEqual(early["alerted"], 0)
        self.assertFalse(
            AttendanceNotificationLog.objects.filter(
                notification_type="pending_logout"
            ).exists()
        )
        late = scan_pending_logouts(now=self._at(18, 5))
        self.assertEqual(late["alerted"], 1)
        again = scan_pending_logouts(now=self._at(18, 20))
        self.assertEqual(again["alerted"], 0)
        self.assertEqual(
            AttendanceNotificationLog.objects.filter(
                notification_type="pending_logout", status="sent"
            ).count(),
            1,
        )

    @patch("attendance.timetraix_notify.EmailMessage")
    def test_pending_logout_is_not_sent_without_a_deadline(self, message_cls):
        self.setting.missed_logout_deadline = None
        self.setting.save()
        message_cls.return_value.send.return_value = 1
        result = scan_pending_logouts(now=self._at(23, 0))
        self.assertEqual(result["alerted"], 0)
        message_cls.assert_not_called()

    @patch("attendance.timetraix_notify.EmailMessage")
    def test_closed_attendance_is_not_pending(self, message_cls):
        self.attendance.attendance_clock_out = time(18, 0)
        self.attendance.save()
        message_cls.return_value.send.return_value = 1
        result = scan_pending_logouts(now=self._at(19, 0))
        self.assertEqual(result["alerted"], 0)

    @patch("attendance.timetraix_notify.EmailMessage")
    def test_clock_in_also_alerts_late_arrival(self, message_cls):
        message_cls.return_value.send.return_value = 1
        # Model.save() double-writes; avoid Model.objects.create(force_insert).
        late = AttendanceLateComeEarlyOut(
            attendance_id=self.attendance,
            type="late_come",
        )
        late.save()
        notify_clock_in(self.emp_a, self.attendance)
        kinds = set(
            AttendanceNotificationLog.objects.values_list(
                "notification_type", flat=True
            )
        )
        self.assertEqual(kinds, {"login", "late_arrival"})

    @patch("attendance.timetraix_notify.EmailMessage")
    def test_skipped_pending_logout_is_not_logged_twice(self, message_cls):
        self.setting.hr_recipient_emails = ""
        self.setting.save()
        first = scan_pending_logouts(now=self._at(18, 5))
        second = scan_pending_logouts(now=self._at(18, 20))
        self.assertEqual(first["alerted"], 0)
        self.assertEqual(second["alerted"], 0)
        self.assertEqual(
            AttendanceNotificationLog.objects.filter(
                notification_type="pending_logout", status="skipped"
            ).count(),
            1,
        )
        message_cls.assert_not_called()

    @patch("attendance.timetraix_notify.EmailMessage")
    def test_pending_logout_sends_after_recipients_are_configured(self, message_cls):
        self.setting.hr_recipient_emails = ""
        self.setting.save()
        scan_pending_logouts(now=self._at(18, 5))
        self.setting.hr_recipient_emails = "hr@viprove.test"
        self.setting.save()
        message_cls.return_value.send.return_value = 1
        result = scan_pending_logouts(now=self._at(18, 10))
        self.assertEqual(result["alerted"], 1)
        self.assertEqual(
            AttendanceNotificationLog.objects.filter(
                notification_type="pending_logout", status="sent"
            ).count(),
            1,
        )
