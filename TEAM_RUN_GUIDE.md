# Timetraix — Team run guide

Share this file with the project zip. Follow the steps in order on **Windows + Docker Desktop + Chrome**.

---

## 1) What you need

1. **Docker Desktop** installed and **running** (whale icon in system tray)
2. **Chrome**
3. This project folder (from the zip), extracted fully

---

## 2) Extract the zip

1. Extract to a short path, for example:
   - `D:\Timetraix\horilla vinayak`
2. Avoid very long paths or OneDrive-locked folders if Docker has trouble mounting files.

---

## 3) Start the app (CMD)

Open **Command Prompt** and run **one line at a time**.

```bat
cd /d "D:\Timetraix\horilla vinayak"
```

(Use your real extract path.)

```bat
docker compose up -d --build
```

First build can take **5–15 minutes**.

```bat
docker compose ps
```

Wait until `web` shows **(healthy)** and port `0.0.0.0:8000->8000/tcp`.

Then open Chrome:

```
http://localhost:8000
```

If the page fails the first time, wait 1–2 minutes and refresh (first boot can be slow).

---

## 4) Login credentials

### Two logins

| Role | Username | Password | Access |
|---|---|---|---|
| **Admin** | `admin` | `Admin@Alpha#2026` | Full access (superuser): settings, roles and permissions, company and email config, payroll, backups |
| **HR** | `HR` | `Q12345678#` | Everything HR needs: employees, Timetraix (attendance), leave, recruitment, onboarding, performance, assets, helpdesk. No system settings, role management, payroll or backups |

Change both passwords after first sign-in (profile menu > Change password).
HR permissions live in the "Alpha HR" group (Settings > Roles); `python manage.py setup_timetraix_pilot` re-creates both accounts.

URL: `http://localhost:8000/login/`

### Team employees (for Login / Logout testing)

Password for **all** team members: `Alpha@2026#`  
Login username = **email**

| ID | Name | Role | Login | Password |
|---|---|---|---|---|
| 1 | Usha Jagadish | Manager | `training@viproveinfotech.in` | `Alpha@2026#` |
| 2 | Ramya | HR | `hr@viproveinfotech.in` *(or `HR`)* | `Q12345678#` |
| 3 | Akshatha M | Project Co-ordinator/BA | `akshatha.003@gmail.com` | `Alpha@2026#` |
| 4 | Anitha | Development | `anitaasb2003@gmail.com` | `Alpha@2026#` |
| 9 | Mohith M L | Deployment Lead | `mohithmanu69@gmail.com` | `Alpha@2026#` |
| 5 | Prince | Frontend Developer | `princesherawat7@gmail.com` | `Alpha@2026#` |
| 6 | Sushma M K | QA | `mksushma41@gmail.com` | `Alpha@2026#` |
| 7 | Vinayak M | DBA | `vinayakmm09@gmail.com` | `Alpha@2026#` |
| 8 | Yallappa Gouda | Backend Developer | `kirandsang@gmail.com` | `Alpha@2026#` |

### Refresh pilot users (if login fails on a fresh machine)

```bat
cd /d "D:\Timetraix\horilla vinayak"
docker compose exec -T web python manage.py setup_timetraix_pilot
```

Then try `HR` / `Q12345678#` again.

---

## 5) How to test (quick)

1. Open `http://localhost:8000/login/`
2. Sign in as **HR** (`HR` / `Q12345678#`)
3. In the top header, use **Login** / **Logout** (attendance punch — not the same as website sign-in)
4. After **Login**, the button should switch to **Logout** and the stopwatch should run
5. After **Logout**, it pauses; next **Login** the same day resumes the total
6. Sign out of HR, then sign in as a team employee (`akshatha.003@gmail.com` / `Alpha@2026#`) and repeat Login/Logout

### Attendance rules already set

- Shift: **09:00–18:00**
- Grace: **30 minutes** (late after **09:30**)
- Early out: logout before **18:00**
- Missed logout: still logged in after **18:00**

### Mail alerts

Alerts go to: `hr@viproveinfotech.in`  
Mail works only if **Settings → Mail server** is configured (Gmail App Password). If mail is not set up, Login/Logout still works in the app.

---

## 6) Avoid SQLite / yellow-screen errors (important)

This project uses **SQLite + Docker on Windows**. To avoid `unable to open database file` / DB lock:

1. Keep Docker Desktop running before `docker compose up`
2. Do **not** open `data\TestDB.sqlite3` in another tool while the app is running
3. Do **not** run multiple copies of the same project at once
4. Prefer a single `web` worker (already set in `docker-compose.yml`)
5. If you see a yellow Django error about the database:

```bat
cd /d "D:\Timetraix\horilla vinayak"
docker compose stop scheduler
docker compose up -d --force-recreate web
docker compose ps
```

Wait until `web` is **(healthy)**, then:

```bat
docker compose up -d scheduler
```

Hard refresh Chrome: **Ctrl + F5**

If it still fails, fully restart:

```bat
docker compose down
docker compose up -d --build
```

---

## 7) Useful commands

Check status:

```bat
docker compose ps
```

View web logs:

```bat
docker compose logs --tail=50 web
```

Stop everything:

```bat
docker compose down
```

Start again later (faster, no rebuild):

```bat
cd /d "D:\Timetraix\horilla vinayak"
docker compose up -d
```

---

## 8) Pass this to teammates

1. Send them the **project zip** + this file (`TEAM_RUN_GUIDE.md`)
2. Tell them: install Docker Desktop → extract zip → run the CMD steps in section 3
3. Share credentials from section 4
4. Ask them to hard refresh (**Ctrl + F5**) after first successful start
