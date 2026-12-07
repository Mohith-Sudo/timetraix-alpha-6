# Alpha - Glass Theme v4

Run:  python manage.py runserver   (first start can take a minute; then hard-refresh Ctrl+F5)

## Logins
| Role  | Username | Password          | Access |
|-------|----------|-------------------|--------|
| Admin | admin    | Admin@Alpha#2026  | Full access (superuser) |
| HR    | HR       | Q12345678#        | HR modules; no settings / roles / payroll / backups ("Alpha HR" group) |

## v4 changes
- Login page rebuilt from the approved design (aurora panel, serif wordmark, instant "Signing in..." state).
- New glossy cursors (arrow / hand / text beam) in static/cursors.
- Readable text everywhere (light + dark mode), no white-on-white; dark mode covers menus, tables, drawers.
- Header icons register on the first click (hover no longer moves them).
- Content area is pinned to the glass frame (no spill past the bottom edge).
- More vivid palette and animated aurora; coloured gradient KPI tiles.
- HR / admin accounts + "Alpha HR" permission group (attendance/timetraix_pilot.py).
- Alert mail goes to hr@viproveinfotech.in; mail is sent in the background so Login/Logout is instant.
