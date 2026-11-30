# Editorial Workflow

A small newsroom workflow app built with Django. Writers can draft stories in their sections, and editors can review, schedule, and publish them. The app also keeps a history of article changes and team activity.

## What you can do

- Sign in with an email address as a writer or editor. Public sign-up creates writer accounts.
- Organize writers into sections, assign co-writers to stories, and archive or restore sections.
- Move articles through Draft, In Review, Approved, Scheduled, and Published.
- Revise published stories while keeping a record of earlier versions.
- Comment on articles and review their activity timeline.
- Search and filter stories, schedule or unpublish several at once, and export the calendar as CSV.
- See dashboard summaries, publication trends, overdue schedules, and in-app notifications.
- Promote a writer to editor after approval from two different editors.

## Run it locally

You'll need Python 3.12 or newer and pip. From the project folder, run:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Then open <http://127.0.0.1:8000/>. By default, local development uses SQLite and stores its database in `db.sqlite3`. The demo seed command adds sample users, sections, assignments, and articles. It won't overwrite existing users; sample articles are added only if the database has none.

### Demo sign-ins

| Role | Email | Password |
|---|---|---|
| Editor | `maya.editor@newsroom.test` | `editor1234` |
| Editor | `omar.editor@newsroom.test` | `editor1234` |
| Writer | `elena.writer@newsroom.test` | `writer1234` |
| Writer | `devon.writer@newsroom.test` | `writer1234` |

These accounts are for local demos only. Their credentials are public, so don't use them for real accounts.

## Settings and database

The app reads configuration from `.env` in the project root. Start with `.env.example` and set these values as needed:

- `DJANGO_SECRET_KEY`: keep a private, randomly generated value for deployment. The built-in fallback is for local development only.
- `DJANGO_DEBUG`: leave enabled locally; turn it off in production.
- `DJANGO_ALLOWED_HOSTS`: comma-separated host names served by Django.
- `DJANGO_CSRF_TRUSTED_ORIGINS`: trusted origins, when needed.
- `DATABASE_URL`: optional PostgreSQL connection URL. Leave it empty to use SQLite locally. The app accepts `postgres://` and `postgresql://` URLs.

Dates and schedule forms use India Standard Time (`Asia/Kolkata`). Timestamps are stored in UTC and displayed in IST.

## Run checks

```powershell
python manage.py test
python manage.py check
python manage.py makemigrations --check --dry-run
```

The tests cover permissions, section and article assignments, workflow transitions, revisions, search and filtering, bulk actions, CSV export, and overdue alerts.

## Deploy

This project renders its pages with Django, so the browser interface and server-side code are part of the same app. The included `render.yaml` is a starting point for deploying the app and a PostgreSQL database on Render. Push the repository, create a Blueprint in Render, connect it to the repo, and apply it. The Blueprint installs dependencies, collects static files, runs migrations, and checks the `/healthz` endpoint.

After deployment, run `python manage.py seed_demo` once against the deployment database if you need the reviewer demo accounts and sample articles. The Blueprint doesn't run this command automatically. The first editor in a fresh deployment must be created in Django Admin by a superuser; after that, editors can approve writer promotions in the app.

The included Blueprint uses Render's free PostgreSQL plan. Render's [free service limits](https://render.com/docs/free) can change; check them before relying on a free database for persistent data. Free web services may also spin down while idle.

## Project map

- `accounts/` — user accounts, sign-in, roles, and demo data.
- `editorial/` — newsroom models, article workflows, forms, and views.
- `templates/` — pages rendered by Django.
- `config/` — Django settings and URL routing.
- `docs/` — architecture, schema, decisions, plans, and AI prompt notes.

For more detail, see [Architecture](docs/architecture.md), [Schema](docs/schema.md), [Plan](docs/plan.md), [Decisions](docs/decisions.md), and [AI prompts](docs/ai-prompts.md).

## Project status

The required application features are implemented. The app is live at <https://editorial-workflow-3zxz.onrender.com> with demo data. See [SUBMISSION.md](SUBMISSION.md) for reviewer links, credentials, and deployment notes.   
