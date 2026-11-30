# Architecture

## System shape

The app is one Django project. Django renders the pages and handles sign-in, permissions, workflow changes, and CSV downloads. Forms use CSRF protection and session cookies; JavaScript is only used for the dashboard chart. Tailwind CSS and Chart.js load from CDNs.

- `accounts/` handles email sign-in, account roles, signup, and demo data.
- `editorial/` holds the newsroom models, forms, views, and services that enforce the article workflow.
- `templates/` contains the dashboard, article and section pages, alerts, and account screens.
- SQLite is the default local database. Setting `DATABASE_URL` selects PostgreSQL. The database URL parser currently supports PostgreSQL schemes only.
- `.env` values are loaded at startup. `WhiteNoise` is enabled when installed and used for static files when `DEBUG=False`.

For local work, run Django's development server with SQLite. In production, the Render Blueprint sets up PostgreSQL, generates secrets, collects static files, runs migrations, and provides a health endpoint. The live app is linked in `SUBMISSION.md`; its demo data is loaded separately after deployment.

## Example request: scheduling several articles

1. An authenticated editor submits selected article IDs and a future publish time to `POST /articles/`.
2. `article_list_view` verifies the editor role, restricts IDs to articles visible to that editor, and processes each selected article independently.
3. For each item, `schedule_article` applies the lifecycle and future-time rules in a transaction and writes its status event. Exceptions are converted into that article's rejection reason, while other items continue.
4. The view renders a per-article outcome list. The article query is still database-filtered and paginated.

The overdue navigation count uses a shared context processor. It queries scheduled articles whose time has passed and excludes dismissals matching that article's current schedule. Dismissal is a POST request and is stored against the schedule timestamp, so a later schedule produces a new alert.

## Writer assignment model

The app distinguishes newsroom membership from story collaboration. An editor assigns writers to a section so they can see its articles and start drafts there. For a particular story, the editor can then assign up to two additional writers from that section. The primary author is separate and does not use one of those slots. The author and assigned co-writers can edit unpublished stories and submit them for review. Being in the same section alone does not let a writer edit someone else's story. Editors keep control of approvals, scheduling, publishing, and unpublishing.

The database allows only slots one and two for additional writers, and each slot can be used once per story. The assignment service also checks that the editor is allowed to assign writers, that each writer belongs to the section, and that the same person is not added twice. A direct story assignment continues to grant access if section membership is later removed. Archived sections stay hidden from writers.

## Editor promotions and notifications

From the Team page, an editor can request a writer's promotion. That editor counts as the first approver; a different editor must approve before the role changes. The request is handled as one transaction, and a writer can have only one pending request at a time. The writer and both editors receive notifications when the promotion is complete. Story assignments also notify the assigned writer. The navigation shows unread counts, and opening a notification marks it as read. Public signup creates writers only, so a superuser must add the first editor through Django Admin.

## Design boundaries

- No separate SPA or REST API: templates and form submissions keep UI validation and server authorization in one application.
- No public editor registration: signup assigns the writer role server-side; subsequent writer promotions require two distinct editor approvals.
- Timeline immutability is enforced in model/queryset operations and Django admin, not against direct database access by a database owner.
- Scheduling records a future publish time, but no background worker publishes articles automatically. Editors publish scheduled items through the workflow.
