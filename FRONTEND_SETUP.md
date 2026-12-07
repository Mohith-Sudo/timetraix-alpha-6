# Timetraix Horilla – setup for frontend (Prince)

This zip is the **integrated** project (Mohith + Vinayak + Yellapa) from:
`horilla vinayak`

## What you need
- Docker Desktop installed and **running**
- Chrome browser

## Start the app (Command Prompt)

1. Extract the zip to a folder, e.g. `D:\Timetraix\horilla vinayak`

2. Open Command Prompt and run **one line at a time**:

```bat
cd /d "D:\Timetraix\horilla vinayak"
```

(Use your real extract path.)

```bat
docker compose up -d --build
```

First build can take several minutes.

```bat
docker compose ps
```

Wait until `web` shows **(healthy)** and port `0.0.0.0:8000->8000/tcp`.

3. Open Chrome:
```
http://localhost:8000
```

## Login

### Shared Admin / HR (all team members — permanent)
- Username: `HR`
- Password: `Q12345678#`

### Pilot / dummy employees (punch testing)
- Password for **all** TTX users: `Test@12345`
- Login with the employee **email** (examples below after setup)

Apply / refresh pilot data:

```bat
docker compose exec -T web python manage.py setup_timetraix_pilot
```

That command also sets:
- Timetraix Standard shift **09:00–18:00**
- **30‑minute** grace (late only after **09:30**)
- HR alert inbox: `hr@viproveinfotech.in`
- Company branding: **Timetraix** (not Horilla)

**Note:** Fresh Docker DB may not include the same admin/data as Mohith’s machine. Prefer `setup_timetraix_pilot` after first boot.

## What to check (frontend)
1. Login page / layout
2. Attendance check-in / check-out UI
3. Attendances list (Missed Logout column)
4. Responsive layout on desktop

## Stop
```bat
docker compose down
```

## Pilot-only passwords
Shared `Test@123` is for Timetraix testing only — not for real employees.
