from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("attendance", "0013_alter_attendanceconflictresolution_resolution"),
        ("base", "0001_initial"),
        ("employee", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="AttendanceAlertSetting",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "hr_recipient_emails",
                    models.TextField(
                        blank=True,
                        default="",
                        help_text="Approved HR addresses, separated by commas. Alerts are not sent until at least one address is saved.",
                        verbose_name="HR notification recipients",
                    ),
                ),
                (
                    "notify_login",
                    models.BooleanField(default=True, verbose_name="Login alert"),
                ),
                (
                    "notify_logout",
                    models.BooleanField(default=True, verbose_name="Logout alert"),
                ),
                (
                    "notify_late",
                    models.BooleanField(default=True, verbose_name="Late arrival alert"),
                ),
                (
                    "notify_pending_logout",
                    models.BooleanField(
                        default=True,
                        verbose_name="Pending logout / HR review alert",
                    ),
                ),
                (
                    "missed_logout_deadline",
                    models.TimeField(
                        blank=True,
                        help_text="Local time (Asia/Kolkata) after which an open login becomes Pending Logout. Leave empty until HR approves the deadline.",
                        null=True,
                        verbose_name="Missed logout deadline",
                    ),
                ),
                (
                    "is_active",
                    models.BooleanField(default=True, verbose_name="Active"),
                ),
                (
                    "company_id",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        to="base.company",
                        verbose_name="Company",
                    ),
                ),
            ],
            options={
                "verbose_name": "Attendance alert setting",
                "verbose_name_plural": "Attendance alert settings",
            },
        ),
        migrations.CreateModel(
            name="AttendanceNotificationLog",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "notification_type",
                    models.CharField(
                        choices=[
                            ("login", "Login"),
                            ("logout", "Logout"),
                            ("late_arrival", "Late arrival"),
                            ("pending_logout", "Pending logout / HR review"),
                        ],
                        max_length=32,
                    ),
                ),
                ("recipient", models.CharField(blank=True, default="", max_length=254)),
                ("subject", models.CharField(blank=True, default="", max_length=255)),
                ("body", models.TextField(blank=True, default="")),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("sent", "Sent"),
                            ("failed", "Failed"),
                            ("skipped", "Skipped"),
                        ],
                        max_length=16,
                    ),
                ),
                ("error_message", models.TextField(blank=True, default="")),
                ("retry_count", models.PositiveIntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "attendance",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="notification_logs",
                        to="attendance.attendance",
                    ),
                ),
                (
                    "employee",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="attendance_notification_logs",
                        to="employee.employee",
                    ),
                ),
            ],
            options={
                "verbose_name": "Attendance notification log",
                "verbose_name_plural": "Attendance notification logs",
                "ordering": ["-created_at", "-id"],
            },
        ),
    ]
