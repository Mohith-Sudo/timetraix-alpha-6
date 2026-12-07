"""
admin.py

This page is used to register attendance models with admins site.
"""

from django.contrib import admin

from .models import (
    Attendance,
    AttendanceActivity,
    AttendanceAlertSetting,
    AttendanceCycleReport,
    AttendanceLateComeEarlyOut,
    AttendanceNotificationLog,
    AttendanceOverTime,
    AttendanceRequestComment,
    AttendanceValidationCondition,
    AttendanceValidationLog,
    GraceTime,
    WorkRecords,
)

# Register your models here.
admin.site.register(Attendance)
admin.site.register(AttendanceActivity)
admin.site.register(AttendanceOverTime)
admin.site.register(AttendanceLateComeEarlyOut)
admin.site.register(AttendanceValidationCondition)
admin.site.register(GraceTime)
admin.site.register(AttendanceRequestComment)
admin.site.register(WorkRecords)


@admin.register(AttendanceAlertSetting)
class AttendanceAlertSettingAdmin(admin.ModelAdmin):
    """
    Mohith / Alpha: HR notification policy (OD-03 deadline, OD-07 recipients).

    Leave missed_logout_deadline empty until HR approves it. Do not invent a
    grace period or break rule here.
    """

    list_display = (
        "company_id",
        "is_active",
        "missed_logout_deadline",
        "notify_login",
        "notify_logout",
        "notify_late",
        "notify_pending_logout",
    )
    list_filter = ("is_active", "notify_pending_logout")
    search_fields = ("hr_recipient_emails",)
    fieldsets = (
        (
            "Scope",
            {
                "fields": ("company_id", "is_active"),
                "description": (
                    "Leave company empty to apply to every company that does "
                    "not have its own row."
                ),
            },
        ),
        (
            "Recipients (OD-07)",
            {
                "fields": ("hr_recipient_emails",),
                "description": (
                    "Approved HR addresses only. Separate with commas. "
                    "Alerts stay skipped until at least one address is saved."
                ),
            },
        ),
        (
            "Alert types (BR-14)",
            {
                "fields": (
                    "notify_login",
                    "notify_logout",
                    "notify_late",
                    "notify_pending_logout",
                ),
            },
        ),
        (
            "Pending logout deadline (OD-03)",
            {
                "fields": ("missed_logout_deadline",),
                "description": (
                    "Local time (Asia/Kolkata). Empty means pending-logout "
                    "monitoring does nothing until HR approves a deadline."
                ),
            },
        ),
    )


@admin.register(AttendanceNotificationLog)
class AttendanceNotificationLogAdmin(admin.ModelAdmin):
    """Delivery evidence. Rows are written by the mail workflow and are not edited here."""

    list_display = (
        "created_at",
        "notification_type",
        "status",
        "recipient",
        "employee",
        "retry_count",
    )
    list_filter = ("notification_type", "status")
    search_fields = ("recipient", "subject", "error_message")
    readonly_fields = (
        "notification_type",
        "employee",
        "attendance",
        "recipient",
        "subject",
        "body",
        "status",
        "error_message",
        "retry_count",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AttendanceValidationLog)
class AttendanceValidationLogAdmin(admin.ModelAdmin):
    """Alpha (Vinayak) validation evidence — read-only."""

    list_display = ("created_at", "code", "source", "employee", "message")
    list_filter = ("code", "source")
    search_fields = ("code", "message")
    readonly_fields = (
        "code",
        "message",
        "employee",
        "attendance",
        "source",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AttendanceCycleReport)
class AttendanceCycleReportAdmin(admin.ModelAdmin):
    """Stored 26th→25th cycle Excel packs for HR."""

    list_display = (
        "period_start",
        "period_end",
        "company_id",
        "generated_at",
        "email_ok",
        "emailed_at",
        "status",
    )
    list_filter = ("email_ok", "status", "company_id")
    search_fields = ("recipients", "email_detail")
    readonly_fields = (
        "generated_at",
        "emailed_at",
        "email_ok",
        "email_detail",
        "recipients",
        "status",
        "error_detail",
    )
