# Architecture

## System shape

The application is a single Django project with server-rendered templates. Browser forms submit over HTTPS with CSRF protection and session cookies; JavaScript is limited to chart rendering. Tailwind CSS and Chart.js are loaded from CDNs. Django owns authentication, access checks, HTML responses, CSV output, and domain transitions.

- `accounts/` contains the email-authenticated user model, signup/login views, role checks, and demo seed command.
- `editorial/` contains newsroom models, forms, routes, transactional services, and role-scoped views.
- `templates/` renders the dashboard, article and section workflows, alerts, and account screens.
- SQLite is the default local database. Setting `DATABASE_URL` selects PostgreSQL. The database URL parser currently supports PostgreSQL schemes only.
- `.env` values are loaded at startup. `WhiteNoise` is enabled when installed and used for static files when `DEBUG=False`.

Development uses Django's local server and SQLite. A Render Blueprint is prepared with PostgreSQL, generated secrets, static collection, migrations, and a health endpoint, but it has not yet been connected to a hosting account or deployed. See `SUBMISSION.md` for the live URL once deployment is complete.

## Example request: scheduling several articles

1. An authenticated editor submits selected article IDs and a future publish time to `POST /articles/`.
2. `article_list_view` verifies the editor role, restricts IDs to articles visible to that editor, and processes each selected article independently.
3. For each item, `schedule_article` applies the lifecycle and future-time rules in a transaction and writes its status event. Exceptions are converted into that article's rejection reason, while other items continue.
4. The view renders a per-article outcome list. The article query is still database-filtered and paginated.

The overdue navigation count uses a shared context processor. It queries scheduled articles whose time has passed and excludes dismissals matching that article's current schedule. Dismissal is a POST request and is stored against the schedule timestamp, so a later schedule produces a new alert.

## Writer assignment model

There are two distinct relationships. A **section assignment** is newsroom membership: an editor adds a writer to a section, allowing that writer to view section articles and create drafts in it. An **article assignment** is a specific collaboration: the editor may assign up to two additional writers, chosen from that section's writers. The article's primary author is a separate field and does not consume either collaborator slot. The primary author and directly assigned writers can edit unpublished content and submit it for review; section membership alone does not grant edit access to another writer's article. Editors retain workflow authority, including approval, scheduling, publication, and unpublishing.

The article assignment join table has only two slot values and a unique `(article, slot)` constraint, so the database cannot store a third additional writer. A transactional service also enforces editor-only assignment, section eligibility, and duplicate prevention. Direct article assignment keeps article access if section membership is later removed, while archived sections remain hidden from writers.

## Editor promotions and notifications

An editor starts a promotion request for a writer from the Team page. The requesting editor is recorded as approval one; a different editor must approve the pending request. Approval is transactional, the writer role changes only once two distinct editors have approved, and a partial unique constraint allows only one pending request per writer. The promoted account and both participating editors receive in-app notifications. Article assignment also creates an inbox notification for the writer. The shared navigation shows unread counts; notification links mark their item read and open the relevant article or Team page. Public signup continues to create writers only, so a first editor must be provisioned through Django Admin by a superuser.

## Design boundaries

- No separate SPA or REST API: templates and form submissions keep UI validation and server authorization in one application.
- No public editor registration: signup assigns the writer role server-side; subsequent writer promotions require two distinct editor approvals.
- No background scheduler currently publishes articles automatically. Overdue alerts identify scheduled articles that remain unpublished after their target time; an editor must publish them.
- Timeline immutability is enforced in model/queryset operations and Django admin, not against direct database access by a database owner.
