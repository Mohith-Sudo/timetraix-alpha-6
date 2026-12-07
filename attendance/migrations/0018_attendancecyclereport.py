from django.db import migrations, models
import django.db.models.deletion
import horilla.models


class Migration(migrations.Migration):

    dependencies = [
        ("attendance", "0017_test_gate_align"),
        ("base", "0001_initial"),
        ("employee", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="AttendanceCycleReport",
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
                ("period_start", models.DateField(verbose_name="Period start")),
                ("period_end", models.DateField(verbose_name="Period end")),
                (
                    "cycle_start_day",
                    models.PositiveSmallIntegerField(
                        default=26, verbose_name="Cycle start day"
                    ),
                ),
                (
                    "file",
                    models.FileField(
                        blank=True,
                        null=True,
                        upload_to=horilla.models.upload_path,
                        verbose_name="Excel file",
                    ),
                ),
                ("generated_at", models.DateTimeField(auto_now_add=True)),
                ("emailed_at", models.DateTimeField(blank=True, null=True)),
                ("email_ok", models.BooleanField(default=False)),
                ("email_detail", models.TextField(blank=True, default="")),
                ("recipients", models.TextField(blank=True, default="")),
                (
                    "status",
                    models.CharField(
                        choices=[("ready", "Ready"), ("failed", "Failed")],
                        default="ready",
                        max_length=16,
                    ),
                ),
                ("error_detail", models.TextField(blank=True, default="")),
                (
                    "company_id",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="attendance_cycle_reports",
                        to="base.company",
                        verbose_name="Company",
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="attendance_cycle_reports_created",
                        to="employee.employee",
                    ),
                ),
            ],
            options={
                "verbose_name": "Attendance cycle report",
                "verbose_name_plural": "Attendance cycle reports",
                "ordering": ["-period_end", "-id"],
            },
        ),
        migrations.AddIndex(
            model_name="attendancecyclereport",
            index=models.Index(
                fields=["period_start", "period_end"],
                name="attendance__period__b8f2c1_idx",
            ),
        ),
    ]
