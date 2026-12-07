# Mohith – Timetraix changes (share with team)

**Role:** Automation, Notifications & Deployment Lead  
**Project:** Timetraix on Horilla HR 2.0  
**BRD:** VIPROVE_Timetraix_brd.docx (Mohith section)

Click each path in Cursor to open the file. Copy this whole note to teammates.

---

## How to run (quick)

From folder `horilla-hr-2.0` (where `manage.py` is):

```bash
# Activate venv (Windows)
.\.venv\Scripts\activate

# 1) Run Mohith module tests
python manage.py test attendance.tests.test_timetraix_notify -v 2

# 2) Manual pending-logout + retry failed mail (scheduler fallback)
python manage.py send_pending_logout_alerts

# 3) Background scheduler (includes job timetraix_pending_logout every 15 min)
python manage.py run_scheduler
```

### See it in the UI / admin

1. Start the app as you normally do (`python manage.py runserver`).
2. Django admin → **Attendance alert settings**  
   - Add HR emails  
   - Set **Missed logout deadline** only after HR approves (OD-03)  
3. Django admin → **Attendance notification logs** (read-only)  
   - Shows `sent` / `failed` / `skipped`
4. Employee clock-in / clock-out triggers login / late / logout alerts.

Full ops checklist: [TIMETRAIX_DEPLOYMENT.md](TIMETRAIX_DEPLOYMENT.md)

---

## Files changed / added (Mohith)

| # | File | What changed |
|---|------|----------------|
| 1 | [timetraix_notify.py](timetraix_notify.py) | **Main module** – send HR mail, write log, retry failures, scan pending logout |
| 2 | [admin.py](admin.py) | Alert settings admin (OD-03/OD-07) + read-only notification log |
| 3 | [models.py](models.py) | `AttendanceAlertSetting` + `AttendanceNotificationLog` (near end of file) |
| 4 | [scheduler.py](scheduler.py) | Job `timetraix_pending_logout` every 15 minutes |
| 5 | [management/commands/send_pending_logout_alerts.py](management/commands/send_pending_logout_alerts.py) | Manual fallback command |
| 6 | [views/clock_in_out.py](views/clock_in_out.py) | Calls `notify_clock_in` / `notify_clock_out` after punch |
| 7 | [tests/test_timetraix_notify.py](tests/test_timetraix_notify.py) | Mohith unit tests (10 tests) |
| 8 | [migrations/0014_attendancealertsetting_attendancenotificationlog.py](migrations/0014_attendancealertsetting_attendancenotificationlog.py) | DB tables for settings + log |
| 9 | [TIMETRAIX_DEPLOYMENT.md](TIMETRAIX_DEPLOYMENT.md) | Deployment / handover notes |
| 10 | [MOHITH_CHANGES.md](MOHITH_CHANGES.md) | This shareable index |
| 11 | [../base/checks.py](../base/checks.py) | Exempt Timetraix alert models from company-scope check warning |

---

## Not Mohith (do not mix with teammates’ work)

- Login/logout UI → Prince  
- Late / working-time / absence business rules → Yellapa  
- Employee master / DB schema / report feeds → Vinayak  
- QA plan / user guide lead → Sushma  
- BRD / coordination → Akshata  

---

## What to tell the team in one line

> Mohith owns HR email alerts + notification log + pending-logout scheduler + deployment notes. Punch hooks are in `clock_in_out.py`; core logic is `timetraix_notify.py`.
