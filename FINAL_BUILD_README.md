# Timetraix Alpha-6 — Final Build

This is the **Alpha-6 final build** of Timetraix (Viprove Infotech / Alpha HRMS).

After you clone or download this repository, follow the steps below. When Docker finishes starting, the app should open and work on your machine.

---

## What you need

1. **Windows 10/11** (recommended for the `.bat` launchers)
2. **Docker Desktop** installed and **running** (whale icon in the system tray)
3. **Google Chrome** (or any modern browser)
4. At least **8 GB RAM** free for the first Docker build

---

## Quick start (Windows)

### 1) Get the project

**Option A — clone with Git**

```bat
git clone https://github.com/<YOUR_GITHUB_USER>/timetraix-alpha-6.git
cd timetraix-alpha-6
```

**Option B — download ZIP from GitHub**

1. Open the repository on GitHub
2. Click **Code → Download ZIP**
3. Extract to a short path, for example: `D:\Timetraix\alpha-6`
4. Open that folder in File Explorer

### 2) Start the app

1. Make sure **Docker Desktop is running**
2. Double-click **`START-ALPHA.bat`**
3. First run may take **5–15 minutes** while Docker builds images
4. Chrome should open: [http://localhost:8000](http://localhost:8000)

If the page does not load yet, wait 1–2 minutes and refresh.

### 3) Stop the app

Double-click **`STOP-ALPHA.bat`**

---

## Login credentials (pilot)

| Role  | Username | Password         |
|-------|----------|------------------|
| Admin | `admin`  | `Admin@Alpha#2026` |
| HR    | `HR`     | `Q12345678#`     |

More team logins: see **`TEAM_RUN_GUIDE.md`**.

Change passwords after first sign-in in a real deployment.

---

## Command-line start (any OS with Docker)

From the project root (the folder that contains `docker-compose.yml`):

```bash
docker compose up --build -d
```

Check status:

```bash
docker compose ps
```

Open: [http://localhost:8000](http://localhost:8000)

Stop:

```bash
docker compose down
```

Rebuild only when needed:

```bash
docker compose up --build -d
```

On Windows, `START-ALPHA.bat build` does the same rebuild.

---

## Important notes for a clean download

- **Do not commit / do not need** local `venv`, `.venv`, or `.env` — Docker uses the Compose defaults for this pilot build.
- First boot can be slow (migrations + image build). Later starts with `START-ALPHA.bat` are much faster.
- If port **8000** is busy, stop the other app or change the port mapping in `docker-compose.yml`.
- For full team instructions, branding, and attendance cycle Excel notes, also read:
  - `TEAM_RUN_GUIDE.md`
  - `README.md` (upstream Horilla / Timetraix technical docs)

---

## Alpha-6 highlights in this build

- Login UI cleanup (no Midnight theme toggle / slash hint on login)
- Faster Windows start script (`START-ALPHA.bat` / `STOP-ALPHA.bat`)
- Attendance **26th → 25th cycle Excel** for HR (auto on the 25th + download / generate in Timetraix)
- Filter panel polish on Attendances (floating sheet)

---

## If something fails

1. Confirm Docker Desktop is running
2. Run `START-ALPHA.bat build` once
3. Wait until `docker compose ps` shows `web` as healthy / running
4. Hard-refresh the browser (`Ctrl+F5`)
5. See `TEAM_RUN_GUIDE.md` for more troubleshooting

---

## License

LGPL v2.1 — see `LICENSE`. Timetraix is based on Horilla HRMS; upstream attribution remains in the repository.
