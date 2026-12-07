# Yellapa – Timetraix changes (integrated into Vinayak main folder)

**Owner:** Yellapa (Backend & Business Logic)  
**Integrated with:** Vinayak validation + Mohith notifications  
**Folder:** `D:\Mohith\horilla vinayak`

## What was added

| Piece | Path |
|---|---|
| Missed-logout predicate | `attendance/methods/missed_logout.py` |
| Late / working-time / mark pending | `attendance/methods/attendance_rules.py` |
| DB flag | `Attendance.is_missed_logout` + migration `0016_attendance_is_missed_logout.py` |
| Scheduler job | `mark_missed_logouts` in `attendance/scheduler.py` |
| Report helpers | `timetraix_late_and_duration` + anomaly counts in `timetraix_reports.py` |
| Notify bridge | `scan_pending_logouts` also sets `is_missed_logout` |
| Tests | `attendance/tests/test_timetraix_attendance_rules.py` |

## What was NOT replaced

- Vinayak `timetraix_validation.py` still owns web punch BR-04/05 gates
- Mohith `timetraix_notify.py` still owns email + OD-03 deadline
- Existing Mohith/Vinayak migrations and admin settings left intact

## How the three parts fit

1. **Yellapa** flags `is_missed_logout` (shift end / HR deadline)
2. **Mohith** emails HR for pending logout (`timetraix_pending_logout` job)
3. **Vinayak** validates punches and exposes report feeds (now includes Yellapa fields)

## Quick verify (Command Prompt)

```bat
cd /d "D:\Mohith\horilla vinayak"
docker compose exec web python manage.py migrate attendance
docker compose exec web python manage.py test attendance.tests.test_timetraix_attendance_rules --verbosity=2
```

Expect: `Ran 10 tests` → `OK`
