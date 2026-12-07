# Timetraix – Notifications & Deployment (Mohith)

Automation, notifications, and operational handover for the Timetraix pilot
built on Horilla HR 2.0. Aligns with BRD workstreams **Notifications**,
**Scheduled monitoring**, and deliverables **notification log**, **deployment
and configuration instructions**.

## What this module does

| Event | When it fires | Log type |
|-------|---------------|----------|
| Login | After successful clock-in | `login` |
| Late arrival | Clock-in after 09:00 (fixed Timetraix shift) | `late_arrival` |
| Logout | After successful clock-out | `logout` |
| Early departure | Clock-out before 18:00 | `early_out` |
| Pending logout / HR review | Open login after 18:00 deadline | `pending_logout` |

## Fixed shift policy (Timetraix Standard)

Create / repair the locked **09:00–18:00 Mon–Fri** shift, assign it to TTX /
unassigned employees, enable late/early tracking, and set missed-logout
deadline to 18:00:

```bash
python manage.py ensure_timetraix_policy
```

Or re-run `python manage.py seed_timetraix` (now applies the same policy).

Every attempt is written to **Attendance notification logs** (`sent`, `failed`,
or `skipped`). A mail failure does not undo the punch. Failed rows are retried
by the scheduler or the manual command below.

## Configuration checklist

1. **Time zone** – `TIME_ZONE` must be `Asia/Kolkata` (IST) so deadlines and
   stamps match the BRD.
2. **Mail server** – Settings → Mail server: save one primary outgoing server.
3. **Alert policy** – Django admin → **Attendance alert settings**:
   - `HR notification recipients`: approved addresses (OD-07). Comma-separated.
   - Toggle login / logout / late / pending-logout as HR requires (BR-14).
   - `Missed logout deadline`: pilot default **18:00** via
     `ensure_timetraix_policy` (OD-03). Change only if HR approves a different
     time.
4. **Scheduler** – run background jobs in one process:

   ```bash
   python manage.py run_scheduler
   ```

   Job id: `timetraix_pending_logout` (every 15 minutes).

5. **Manual fallback** (scheduler down, or demo):

   ```bash
   python manage.py send_pending_logout_alerts
   ```

   Sends due pending-logout alerts and retries failed mail.

6. **Evidence** – Admin → **Attendance notification logs** (read-only). Use for
   TC-18 (notification service fails → log + retry).

## Code map (Mohith ownership)

| File | Role |
|------|------|
| `attendance/timetraix_notify.py` | Send mail, write log, retry, pending scan |
| `attendance/models.py` (`AttendanceAlertSetting`, `AttendanceNotificationLog`) | Policy + delivery log |
| `attendance/scheduler.py` (`timetraix_pending_logout`) | Scheduled automation |
| `attendance/management/commands/send_pending_logout_alerts.py` | Manual fallback |
| `attendance/views/clock_in_out.py` | Hooks after punch (`notify_clock_in` / `notify_clock_out`) |
| `attendance/tests/test_timetraix_notify.py` | Module tests |
| `attendance/admin.py` | Alert settings + read-only log |

## Prototype safeguards

- Subjects are prefixed with `[TIMETRAIX]`.
- Mail body states this is a pilot alert, not payroll or disciplinary evidence.
- Do not hard-code grace period, break deduction, or missed-logout deadline.
- Do not use these alerts for official HR decisions until management sign-off.

## Verify before demo (Gate G4)

```bash
python manage.py test attendance.tests.test_timetraix_notify
python manage.py send_pending_logout_alerts
```

Demonstrate: login/late/logout mail (or skipped/failed log), pending-logout after
deadline, and a failed send that retries.
