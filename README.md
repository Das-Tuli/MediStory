# MediStory

**Clear, doctor-verified visual medicine.**

MediStory is a full-stack web application that explains medical conditions through plain-language, scene-by-scene visual stories written by verified doctors. Patients can explore diseases, read illustrated stories with video, save bookmarks, rate content, ask questions, follow doctors, and send private messages — while administrators verify doctor credentials.

<p align="center">
  <a href="https://medistory.onrender.com">
    <img src="https://img.shields.io/badge/Live%20Demo-medistory.onrender.com-0ea5e9?style=for-the-badge&logo=render&logoColor=white" alt="Open MediStory Live Demo" />
  </a>
</p>

## Key Features

- **Role-based panels:** Separate portals for **Patients**, **Doctors**, and **Administrators**.
- **Visual medical storytelling:** Disease guides and scene-by-scene stories with images, video, captions, and plain-language explanations.
- **Doctor verification & admin panel:** Doctors upload credentials stored privately; administrators review, approve, reject (with reason), or revoke access at `/admin-panel/`.
- **Community & messaging:** Follow verified doctors, ask questions, request new disease guides, and exchange private messages.
- **Interactive engagement:** Likes, bookmarks, star ratings, and a doctor points/badge system powered by HTMX and Alpine.js.
- **Medical source finder:** Doctors can search citable **MedlinePlus** and **PubMed** references directly from the content forms.
- **PWA & accessibility:** Installable web app (`manifest.webmanifest`, service worker, offline fallback) with accessibility checks (`scripts/a11y_lint.py`, `scripts/contrast_check.py`).

## Tools & Technologies

| Layer | Stack |
|---|---|
| **Backend** | Python 3.12, Django 5 |
| **Frontend** | HTML5, Tailwind CSS, HTMX, Alpine.js |
| **Database** | PostgreSQL (Production — Render / Neon), SQLite (Local), MySQL (Optional) |
| **Static & Media** | WhiteNoise, Django media serving (images & MP4 video) |
| **Server & Hosting** | Gunicorn, Render (Blueprint `render.yaml`) |
| **External APIs** | MedlinePlus Health Topics, PubMed E-utilities (NCBI) |
| **PWA & Tooling** | Web App Manifest, Service Worker, Git/GitHub |

## Demo Accounts

Password for all demo accounts: `password123`

| Role | Email |
|---|---|
| **Administrator** | `admin@medistory.org` |
| **Doctor** | `dr.rahman@medistory.org` |
| **Doctor** | `dr.sarah@medistory.org` |
| **Patient** | `alex.patient@medistory.org` |
| **Patient** | `maria.user@medistory.org` |

## Run Locally

```bash
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open `http://127.0.0.1:8000` in your browser.

### Optional Environment Variables

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string (Neon / Render). Defaults to SQLite if unset. |
| `DJANGO_SECRET_KEY` | Secret key for production deployments. |
| `DJANGO_DEBUG` | `1` for local development, `0` for production. |
| `TAILWIND_CDN` | `1` to use Tailwind CDN, `0` to serve compiled `static/css/tailwind.css`. |
| `NCBI_API_KEY` / `NCBI_EMAIL` | Optional higher rate limit for PubMed source searches. |

## Project Structure

```text
accounts/     Custom User model, authentication, profiles, admin verification
core/         Diseases, stories, scenes, social messaging, APIs, PWA views
config/       Django settings, URL routing, WSGI/ASGI config
templates/    Base layouts, reusable components, role panels, PWA templates
static/       Theme CSS, JS, bundled images, PWA icons
media/        Uploaded disease, profile, and scene images/videos
scripts/      Accessibility and contrast linting scripts
render.yaml   Render Blueprint deployment config
build.sh      Render build script (install, collectstatic, migrate, seed)
```

## Disclaimer

MediStory is built for educational purposes only and does not replace professional medical advice.
