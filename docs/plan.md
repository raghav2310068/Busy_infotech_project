# Plan

## Build sequence

Work was organized as incremental vertical slices so authorization and domain rules existed before list, batch, and dashboard behavior depended on them.

1. **Foundation and accounts (Goal 1):** Django project, custom email user, role guards, login/signup, seed command.
2. **Sections and assignments (Goals 2 and 5):** section lifecycle, writer assignment join model, scoped section and article access.
3. **Articles, lifecycle, revisions, and history (Goals 3, 4, and 9):** transactional domain services, lifecycle enforcement, revisions, comments, and append-only timeline.
4. **Discovery and batch operations (Goals 6 and 7):** database-side search/filters/sort/pagination, per-article bulk outcomes, calendar CSV.
5. **Dashboard and overdue alerts (Goals 8 and 10):** aggregates and weekly chart, overdue schedule query, navigation count, and dismissal keyed to schedule.
6. **Article-level collaboration:** keep section membership separate from specific story assignments; let editors assign no more than two additional eligible writers per article and permit those writers to edit/submit.
7. **Review and documentation:** focused tests and complete setup/architecture/schema/decision/prompt documentation. Deployment preparation is now captured in a Render Blueprint; connecting the repository, applying the Blueprint, seeding the hosted database, and completing submission details remain.

The first three slices appear in the repository's committed history. Later article lifecycle/dashboard changes were present in the working tree before this completion pass; this pass added Goals 6, 7, and 10 and updated documentation. The working tree changes should be reviewed and committed in meaningful increments; they have not been committed here.

## Follow-up feature

Editor promotion now uses a two-editor approval workflow: one editor requests the promotion and a different editor approves it before the writer's role changes. Article assignments and completed promotions create persistent in-app notifications. A new deployment still needs its initial editor or superuser provisioned through Django Admin.

## Estimates and actual time

The original working notes estimated about 1.5 hours for accounts, 1.5 hours for sections/assignments, and 2 hours for lifecycle/revisions/history. A reliable actual-time log was not retained, so actual totals are unknown and are not reconstructed from memory. The new discovery, bulk, alert, and documentation slices had no recorded estimates.

## Tradeoffs and cuts

No optional stretch feature was prioritized. Automatic scheduled publishing, passage-level comments, revision diffing, and a public preview are not implemented. The hosting configuration targets Render's free tier; its free PostgreSQL database expires after 30 days. The actual deploy and live `SUBMISSION.md` details remain outstanding.
