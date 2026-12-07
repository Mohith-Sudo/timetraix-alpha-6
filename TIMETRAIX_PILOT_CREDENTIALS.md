# Timetraix pilot credentials

Run after deploy:

```bat
python manage.py setup_timetraix_pilot
```

## Two logins

| Role | Username | Password | Access |
|---|---|---|---|
| Admin | `admin` | `Admin@Alpha#2026` | Full access (superuser) |
| HR (Ramya) | `HR` | `Q12345678#` | HR access: employees, Timetraix (attendance), leave, recruitment, performance, assets, helpdesk. No system settings, roles, payroll or backups |

Change both passwords after first sign-in. `python manage.py setup_timetraix_pilot` re-creates both accounts.
(Old username `11` is renamed to `admin` by `setup_timetraix_pilot`.)

## HR notification inbox

All login / logout / late / early-out / missed-logout alerts go to:

`hr@viproveinfotech.in`

Mail server must be configured in Settings → Mail server for delivery.

## Viprove Infotech / Timetraix team members

Password for team employee logins: `Alpha@2026#`  
Login username = email  
Company: `Viprove Infotech`  
Shift: `09:00–18:00 (9-6)` (all employees except Admin)

| Employee ID | Name | Designation | Reporting Manager | Email / Login | Password |
|---|---|---|---|---|---|
| VIP001 | Usha Jagadish | Manager | - | `training@viproveinfotech.in` | `Alpha@2026#` |
| VIP002 | Ramya | HR | Usha Jagadish | `hr@viproveinfotech.in` *(or username `HR`)* | `Q12345678#` |
| VIP003 | Akshatha M | Project Co-ordinator/Business Analyst | Usha Jagadish | `akshatha.003@gmail.com` | `Alpha@2026#` |
| VIP004 | Anitha | Development | Usha Jagadish | `anitaasb2003@gmail.com` | `Alpha@2026#` |
| VIP005 | Prince | Frontend Developer | Usha Jagadish | `princesherawat7@gmail.com` | `Alpha@2026#` |
| VIP006 | Sushma M K | QA | Usha Jagadish | `mksushma41@gmail.com` | `Alpha@2026#` |
| VIP007 | Vinayak M | DBA | Usha Jagadish | `vinayakmm09@gmail.com` | `Alpha@2026#` |
| VIP008 | Yallappa Gouda | Backend Developer | Usha Jagadish | `kirandsang@gmail.com` | `Alpha@2026#` |
| VIP009 | Mohith M L | Deployment Lead | Usha Jagadish | `mohithmanu69@gmail.com` | `Alpha@2026#` |

You can still **Create** more employees in the app later; Timetraix Standard shift stays locked to 09:00–18:00.

## Attendance rules (already wired)

- Shift: **09:00–18:00** (fixed)
- Grace: **30 minutes** → on time until **09:30**; late + email after 09:30
- Early out: checkout before **18:00**
- Missed logout: open login after **18:00** + email
