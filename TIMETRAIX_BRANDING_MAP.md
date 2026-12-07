# Timetraix branding map

## Applied changes

- The active Django configuration now lives in `timetraix.settings`, with URL, ASGI, and WSGI entry points in `timetraix/`.
- The prior `horilla.settings`, `horilla.urls`, `horilla.asgi`, and `horilla.wsgi` imports remain as compatibility shims.
- The runtime sign-in template is a responsive split-screen Timetraix experience; it continues posting to the existing Django login view, supports username/email authentication, and offers session-duration control.
- The analytics dashboard keeps its live KPI/chart endpoints and now has a personalized Timetraix welcome banner; brand and motion styles respect reduced-motion preferences.
- `horilla_tour/migrations/0090_brand_existing_tours.py` updates already-stored tour/step copy, including the exact “Welcome to Timetraix 👋” welcome step, without deleting or reseeding tour data.
- `horilla/` remains for shared application code, template tags, models, and middleware; Django app labels, database identifiers, migrations, permissions, and custom dashboard behavior are preserved.
- The project directory has no `.git` metadata, so Git status, commit history, and a branch-based backup are unavailable.

## Mapping

| Original name | New name | Files affected | Status |
| --- | --- | --- | --- |
| Horilla (visible product brand) | Timetraix HRMS | Active theme login, application shell, sidebar, setup, password reset, settings/about, and company-selection templates; root-level error/demo templates; static auth samples; `README.md`; PWA manifest | Updated |
| Horilla logo and default favicon references | Timetraix SVG logo, email PNG, touch icon, and doodle illustration | Active theme auth/sidebar/company templates, root templates, onboarding and recruiting templates, password-reset email branding, `static/images/ui/timetraix-logo.svg`, `static/images/ui/timetraix-logo-light.svg`, `static/images/ui/timetraix-logo.png`, `static/images/ui/timetraix-doodle.svg`, `static/favicons/timetraix-icon.svg`, `static/favicons/timetraix-icon.png` | New assets referenced; original upstream files retained |
| Horilla email placeholder domain | `admin@timetraix.com` | Active login and setup forms, plus root template duplicates | Updated |
| Red/orange product accents | Timetraix blue palette and design tokens | `static/css/timetraix.css`, active application shell/auth/setup templates, dashboard and form styles, `static/build/manifest.json` | Updated; status and warning colors remain semantic |
| Shared app defaults, help, exports, and guided tour copy | Timetraix | `base/context_processors.py`, onboarding/import hints, report exports and notifications, API docs, and `horilla_tour/migrations/0089_rebrand_default_tours.py` | Updated; upstream API identifiers and legal links retained |
| Django project configuration package | `timetraix/` | Settings, root URLs, ASGI/WSGI entry points, `manage.py`, CI, Docker, and app imports | Renamed; legacy `horilla.*` config imports remain supported |
| WhatsApp secret help text | Timetraix | `whatsapp/models.py`, `whatsapp/migrations/0004_update_app_secret_help_text.py` | Updated without changing the model/database identifiers |
| `horilla` shared app code and `horilla_*` Django apps | Retained | Models, middleware, template tags, app configuration, migrations, permissions, and database identifiers | Preserved for compatibility |
| `horillafilters` template library | Retained | Django template tags and templates | Not renamed; technical identifier, not user-facing branding |
| `horilla_*` Django apps and database identifiers | Retained | App configuration, migrations, permissions, URL configuration | Not renamed; preserves existing database and migration compatibility |
| Horilla upstream attribution and legal notices | Retained | `LICENSE` and upstream references in documentation | Not changed |
