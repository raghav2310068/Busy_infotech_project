# Decisions

Log of real architectural and implementation decisions made while building the Editorial Workflow system. *(Additional entries and any reversed decisions are added as later goals are built.)*

## Decision 1 — Pure Django Templates + Tailwind + Chart.js over Separate SPA

- **Chose:** Server-rendered Django 6 templates styled with Tailwind CSS, using vanilla JS + Chart.js only where interactive UI is needed (bulk-selection reporting, alert dismissal, 8-week chart).
- **Rejected:** Django REST Framework (or FastAPI) paired with a separate React + Vite SPA.
- **Why:** Prior familiarity with Django makes server-side development substantially faster. Keeping the UI in Django templates eliminates CORS configuration, duplicate client/server validation schemas, and a second free-tier frontend deployment—while keeping the entire request path easy to trace in one codebase.

## Decision 2 — Custom User Model with Email Login and Explicit `role` Column

- **Chose:** `accounts.User` inheriting `AbstractUser` with `username = None`, `email` as `USERNAME_FIELD`, and an explicit `role` `CharField` (`editor` | `writer`).
- **Rejected:** Django's default `username`-based `User` combined with `auth.Group` memberships.
- **Why:** Goal 1 requires email-and-password sign-in, and changing `AUTH_USER_MODEL` after initial migrations is painful in Django. A single indexed `role` enum on `User` avoids extra joins on every authorization check and guarantees every user has one unambiguous role (`is_editor` / `is_writer`).

## Decision 3 — `DATABASE_URL` Support with Local SQLite Fallback

- **Chose:** Configuring `config/settings.py` to use PostgreSQL when `DATABASE_URL` is set, and falling back to local `db.sqlite3` when `DATABASE_URL` is empty.
- **Rejected:** Requiring a running local PostgreSQL server for every local test and migration step.
- **Why:** Local PostgreSQL was not running in the initial dev environment, so a SQLite fallback lets tests and development start immediately while keeping the production deployment target (`postgresql://...` on Neon/Supabase + Render) clean via environment variables. *(We will ensure all queries—search, week truncation, and constraints—remain compatible with both SQLite and PostgreSQL.)*

## Decision 4 — *(Pending — will record as Goals 2–5 are implemented)*

- **Chose:**
- **Rejected:**
- **Why:**

## Decision 5 — *(Pending — will record as Goals 6–10 are implemented)*

- **Chose:**
- **Rejected:**
- **Why:**
