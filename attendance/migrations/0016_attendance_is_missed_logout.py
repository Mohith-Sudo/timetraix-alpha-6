# Timetraix Yellapa BR-08: pending / missed logout flag on Attendance.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("attendance", "0015_attendancevalidationlog"),
    ]

    operations = [
        migrations.AddField(
            model_name="attendance",
            name="is_missed_logout",
            field=models.BooleanField(default=False, verbose_name="Missed Logout"),
        ),
        migrations.AddField(
            model_name="historicalattendance",
            name="is_missed_logout",
            field=models.BooleanField(default=False, verbose_name="Missed Logout"),
        ),
    ]
