# Timetraix – Database & Integration (Vinayak)

**Role:** Database & Integration Developer  
**Stack:** Horilla HR on Docker (Postgres) or local SQLite

---

## 1. Data checks (BR-04 / BR-05)

Module: `attendance/timetraix_validation.py`

| Rule | Behaviour |
|------|-----------|
| Valid / active employee | Punch rejected if employee missing, inactive, or has no work info |
| No duplicate login | Second login while already clocked-in is blocked (web + API) |
| Logout after login | Logout without open login blocked; record edit requires out > in |
| Required fields | Manual attendance create requires employee + date (+ clock-in) |

Evidence of blocked attempts: Django admin → **Attendance validation logs**  
(`AttendanceValidationLog`)

Commands:

```bash
python manage.py validate_timetraix_attendance --days 7
```

---

## 2. Report / dashboard data feeds (BR-11 / BR-12 / BR-13)

Module: `attendance/timetraix_reports.py`

| Feed | Function | Underlying Horilla builder |
|------|----------|----------------------------|
| Daily | `timetraix_daily_feed` | `build_daily_rows` |
| Monthly | `timetraix_monthly_feed` | `build_monthly_summary` |
| HR snapshot | `timetraix_hr_dashboard_snapshot` | `attendance_kpi_data` + anomalies |
| Exceptions | `timetraix_attendance_anomalies` | pending logout + validation log |

Export JSON:

```bash
python manage.py export_timetraix_reports
python manage.py export_timetraix_reports --date 2026-11-17 --out /tmp/timetraix_reports.json
```

UI screens that already consume the same builders: Attendance monthly summary, attendance dashboard, main HR dashboard, report pivot.

---

## 3. Notification log + audit log (data side)

| Log | Owner | Where |
|-----|--------|--------|
| Notification delivery log | Mohith | `AttendanceNotificationLog` + `timetraix_notify.py` |
| Validation / rule failures | Vinayak | `AttendanceValidationLog` + `timetraix_validation.py` |
| Missed logout flag + late/duration helpers | Yellapa | `Attendance.is_missed_logout` + `methods/attendance_rules.py` |
| HR correction audit | Stock Horilla | `horilla_audit` + `django-auditlog` on Attendance / Activity |

Admin:

- `/admin/attendance/attendancenotificationlog/`
- `/admin/attendance/attendancevalidationlog/`
- Settings → Audit history (Horilla)

---

## 4. Sample dataset

```bash
python manage.py seed_timetraix
```

Creates department **Timetraix Pilot**, badges `TTX001`–`TTX012`, and a test holiday.  
Attendance punches must be created through Login/Logout so server timestamps apply.

---

## 5. Backup & restore approach

### A) Docker / Postgres (recommended for demo & handover)

**Backup**

```bash
cd "D:\Mohith\horilla vinayak"
docker compose exec -T db pg_dump -U horilla_user horilla_db > timetraix_backup.sql
docker compose exec -T web tar -czf /tmp/timetraix_media.tgz -C /app media
docker compose cp web:/tmp/timetraix_media.tgz ./timetraix_media.tgz
```

**Restore**

```bash
docker compose exec -T db psql -U horilla_user -d horilla_db -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
docker compose exec -T db psql -U horilla_user -d horilla_db < timetraix_backup.sql
docker compose cp ./timetraix_media.tgz web:/tmp/timetraix_media.tgz
docker compose exec -T web tar -xzf /tmp/timetraix_media.tgz -C /app
docker compose exec -T web python manage.py migrate --noinput
docker compose exec -T web python manage.py timetraix_backup_verify
```

### B) Horilla in-app backup

Settings → Backup (`horilla_backup`): Local and/or Google Drive scheduled dumps.  
Use this for ongoing ops; use §A for documented pilot restore drills.

### C) Local SQLite (Vinayak authoring copy)

File: `TestDB.sqlite3` when `DATABASE_URL=sqlite:///TestDB.sqlite3`.  
Copy the file for backup; restore by replacing it (app stopped). Prefer Postgres for team demo.

**Retention (pilot):** keep last 7 daily dumps until management approves OD-10.

**Owner (pilot):** Automation/Deployment lead (Mohith) runs backups; Database lead (Vinayak) verifies restore with `timetraix_backup_verify`.

---

## 6. Verify after deploy / restore

```bash
python manage.py migrate
python manage.py timetraix_backup_verify
python manage.py validate_timetraix_attendance --days 1
python manage.py export_timetraix_reports
```

---

## 7. Files added (Vinayak)

| File | Purpose |
|------|---------|
| `timetraix_validation.py` | BRD punch rules |
| `timetraix_reports.py` | Daily / monthly / HR feeds |
| `models.py` → `AttendanceValidationLog` | Validation evidence |
| `management/commands/validate_timetraix_attendance.py` | Scan anomalies |
| `management/commands/export_timetraix_reports.py` | JSON report feed |
| `management/commands/timetraix_backup_verify.py` | Restore smoke check |
| `TIMETRAIX_DATA.md` | This document |
| `tests/test_timetraix_validation.py` | Unit tests |
