# Timetraix / Horilla — Frontend setup (Prince)

This zip is the **integrated** project (Mohith + Vinayak + Yellapa) in one Horilla app.

## What you need
- Docker Desktop running (Windows)
- Chrome

## Start the app (Command Prompt)

Open CMD in this folder (the one that contains `docker-compose.yml`).

**1**
```bat
docker compose up -d --build
```

**2** Wait 2–5 minutes, then:
```bat
docker compose ps
```
You need `web` = **Up (healthy)** and port `0.0.0.0:8000->8000/tcp`.

**3** Open Chrome:
```
http://localhost:8000
```

## Login

### Shared HR / Admin (all team members)
- Username: `HR`
- Password: `Q12345678#`

### Pilot / dummy employees
- Password for **all**: `Test@12345`
- Login = email, e.g. `ttx001@timetraix.demo` … `ttx010@timetraix.demo`

Refresh pilot data:
```bat
docker compose exec -T web python manage.py setup_timetraix_pilot
```
Full credential sheet: `TIMETRAIX_PILOT_CREDENTIALS.md`

## What to check (frontend)

1. Login page + theme look OK  
2. Attendance → Check-in / Check-out buttons  
3. Double check-in shows error (blocked)  
4. Check-out without login shows error  
5. Attendances list — column **Missed Logout**  
6. Responsive layout on desktop (mobile nice-to-have)

## Stop
```bat
docker compose down
```

## Notes
- One Horilla only — do not run another project on port 8000 at the same time.
- If Chrome shows empty response: wait until `web` is healthy, or run `docker compose restart web`.
- Pilot passwords are for Timetraix testing only — not for real HR use.
