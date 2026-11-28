# Architecture

*(Living architecture documentation — updated as each goal is implemented.)*

## Moving pieces and how they talk to each other

- **Browser:** Renders server-generated HTML styled with Tailwind CSS (CDN), using minimal vanilla JS + Chart.js where dynamic behavior is needed. Communicates with Django over standard HTTPS form submissions and `GET`/`POST` requests with Django CSRF protection and HTTP-only session cookies.
- **Django Web Server (`config/`, `accounts/`, `editorial/`):** Handles routing, session authentication (`accounts.User` via email/password), server-side authorization (`accounts/permissions.py`), transactional domain services (`editorial/services.py`), and rendering templates (`templates/`).
- **Database:** Local SQLite (`db.sqlite3`) during offline development, or managed PostgreSQL via `DATABASE_URL` in production.

## Where each piece runs

- **Development:** Django development server + SQLite on `localhost`.
- **Production target:** Single Render web service (Gunicorn + WhiteNoise static files) connected to a free-tier PostgreSQL instance via environment variables.

## Representative request path end to end

*(Example from Goal 1 — Editor-only Team Directory `GET /team/`):*

1. Browser sends `GET /team/` with the Django session cookie.
2. `SessionMiddleware` + `AuthenticationMiddleware` load `request.user` (`accounts.User`) from the session store.
3. `@editor_required` in `accounts/permissions.py` checks authentication (redirecting to `/login/` if anonymous) and calls `require_editor(request.user)`.
4. If `user.role != "editor"`, `PermissionDenied` triggers HTTP `403` and renders `templates/403.html`.
5. Otherwise, `team_list_view` queries `User.objects.all()` via Django ORM and renders `templates/accounts/team.html`.

## What we decided *not* to build

- **Separate React/SPA frontend:** Avoided duplicate API/validation layers and multi-origin hosting overhead.
- **Self-service Editor registration:** Public signup strictly creates `writer` accounts; `editor` accounts are provisioned via seeding or admin so users cannot self-promote.
