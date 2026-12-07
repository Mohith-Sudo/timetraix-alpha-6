# Vinayak – Timetraix changes (Database & Integration)

**Role:** Database & Integration Developer  
**BRD:** VIPROVE_Timetraix_brd.docx

## How to verify

```bash
python manage.py migrate attendance
python manage.py timetraix_backup_verify
python manage.py validate_timetraix_attendance --days 7
python manage.py export_timetraix_reports
python manage.py test attendance.tests.test_timetraix_validation -v 2
python manage.py test attendance.tests.test_timetraix_attendance_rules -v 2
```

Yellapa backend helpers are integrated here too — see [YELLAPA_CHANGES.md](YELLAPA_CHANGES.md).

Full notes: [TIMETRAIX_DATA.md](TIMETRAIX_DATA.md)

## Files

| File | Purpose |
|------|---------|
| `timetraix_validation.py` | Duplicate login, logout-after-login, active employee, required fields |
| `timetraix_reports.py` | Daily / monthly / HR dashboard data feeds |
| `models.py` → `AttendanceValidationLog` | Validation audit evidence |
| `views/clock_in_out.py` | Web punch hooks |
| `../horilla_api/api_views/attendance/views.py` | API punch hooks |
| `forms.py` | Inactive employee rejected on manual create |
| `admin.py` | Validation log admin |
| `management/commands/seed_timetraix.py` | Dummy TTX employees |
| `management/commands/validate_timetraix_attendance.py` | Scan anomalies |
| `management/commands/export_timetraix_reports.py` | Export feeds |
| `management/commands/timetraix_backup_verify.py` | Backup/restore smoke check |
| `TIMETRAIX_DATA.md` | Schema, feeds, backup/restore |
| `tests/test_timetraix_validation.py` | Unit tests |
