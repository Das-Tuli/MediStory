# MediStory (Django + Tailwind + HTMX)

The original PHP/MySQL MediStory app, ported feature-for-feature to Django 5, Tailwind CSS and HTMX (Alpine.js for small UI state).
Patient panel, doctor panel, points and badges, upload validation and the demo data are all included.
This version adds the first two CSE Project 300 extension tasks: doctor verification with an administrator role, and followers with private messaging (see "Extension tasks" below).

## Run it (Windows, macOS or Linux)

```bash
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py makemigrations accounts core
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open http://127.0.0.1:8000.

Demo logins (password `password123`):

| Role | Email |
|------|-------|
| Doctor | dr.rahman@medistory.org |
| Doctor | dr.sarah@medistory.org |
| Administrator | admin@medistory.org |
| Patient | alex.patient@medistory.org |
| Patient | maria.user@medistory.org |

Create your own administrator with `python manage.py createsuperuser` (it gets the admin role automatically). Administrators land on `/admin-panel/`; the raw Django database admin is at `/django-admin/`.
Run the tests with `python manage.py test`.

## Using MySQL (XAMPP)

Create an empty database, then set environment variables before `migrate`:

```
set MYSQL_DATABASE=medistory
set MYSQL_USER=root
set MYSQL_PASSWORD=
set MYSQL_HOST=127.0.0.1
pip install mysqlclient
```

Without `MYSQL_DATABASE` the app uses SQLite (`db.sqlite3`).

## Tailwind

By default Tailwind loads from its Play CDN, which is fine for development. For production:
`npm install`, `npm run build:css`, and set `TAILWIND_CDN = False` in `config/settings.py`.

## What changed from the PHP version

- One `User` table with a `role` (user, doctor, admin) replaces the separate `users` and `doctors` tables, so an email can belong to only one account.
- Login uses Django sessions and password hashing; logout is a POST with CSRF protection.
- Likes, bookmarks and star ratings use HTMX/Alpine instead of page reloads.
- Uploads are validated by file content (magic bytes), get generated filenames, and are limited to 5 MB (images) and 40 MB (video).
- Doctors see only a badge (Junior under 300, Intermediate 300-699, Expert 700+), never raw points.

## Layout

```
accounts/   custom user, login, register, profiles
core/       diseases, stories, scenes, likes, feedback, bookmarks, requests, questions, points
templates/  base, layouts, components, user/, doctor/, accounts/
static/     theme.css, bundled images
```

## Extension tasks (CSE Project 300), done so far: 1 and 2

Written against this Django port: there is no PHP session or `doctors` table any more, so `is_verified` is a field on the single `User` model and the `follows` composite key is a unique (user, doctor) constraint.

1. **Administrator role and doctor verification.** `/admin-panel/` (administrator only): dashboard, review queue, approve / reject (a reason is required) / revoke. Doctors register as *pending*, upload a licence or certificate at `/doctor/verification/` (PDF, JPG, PNG or WEBP, 8 MB, checked by file content and stored outside the public media folder). Unverified doctors cannot add or edit diseases, stories or scenes or answer questions, and patients only see content from verified doctors. Credential files are served only to administrators and the doctor who uploaded them.
2. **Followers and private messages.** `Follow` and `Message` tables. Fetch API: `POST /api/follow/<doctor>/`, `GET /api/messages/` (conversation list), `GET /api/messages/<user>/?after=<id>` (thread, marks read), `POST /api/messages/<user>/send/` (JSON `{"body": "..."}`). Rules: one patient and one verified doctor; doctors can only write to patients who follow them or wrote first; 2000 characters; 30 messages per minute. Pages: `/user/doctors/` and `/messages/`.

Still to do later: medical source finder, accessibility audit, PWA and upload hardening tests.

### After upgrading an existing database

```
python manage.py makemigrations accounts core
python manage.py migrate
```

Existing doctors become *pending* (unverified). Approve them from the administrator panel, or rebuild the demo data with `python manage.py seed_demo --reset`.

### Tests

```
python manage.py test
```
