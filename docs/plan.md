# Plan

## Build sequence

The work was tackled in small, end-to-end steps. Each slice put its permissions and core rules in place before adding the screens and actions that depend on them.

1. **Foundation and accounts (Goal 1):** Django project, custom email user, role guards, login/signup, seed command.
2. **Sections and assignments (Goals 2 and 5):** section lifecycle, writer assignment join model, scoped section and article access.
3. **Articles, lifecycle, revisions, and history (Goals 3, 4, and 9):** transactional domain services, lifecycle enforcement, revisions, comments, and append-only timeline.
4. **Discovery and batch operations (Goals 6 and 7):** database-side search/filters/sort/pagination, per-article bulk outcomes, calendar CSV.
5. **Dashboard and overdue alerts (Goals 8 and 10):** aggregates and weekly chart, overdue schedule query, navigation count, and dismissal keyed to schedule.
6. **Article-level collaboration:** keep section membership separate from specific story assignments; let editors assign no more than two additional eligible writers per article and permit those writers to edit/submit.
7. **Review and documentation:** focused tests and setup, architecture, schema, decision, and AI-workflow documentation. The application is deployed on Render. Demo account seeding is a separate step from Blueprint deployment.

The finished scope also includes article collaboration, editor promotion approvals, notifications, discovery, bulk actions, overdue alerts, and deployment configuration. The feature checklist and reviewer notes are in `SUBMISSION.md`.

## Follow-up feature

Writer promotions need two different editors: one requests the promotion, and another approves it before the writer's role changes. Article assignments and completed promotions generate in-app notifications. When setting up a new deployment, a superuser still needs to create the first editor through Django Admin.

## Estimates and actual time

The original notes estimated about 1.5 hours for accounts, 1.5 hours for sections and assignments, and 2 hours for the article lifecycle, revisions, and history. I didn’t keep a reliable time log, so I can’t give a trustworthy total. There are no estimates recorded for discovery, bulk actions, alerts, or documentation.

## Tradeoffs and cuts

Automatic publishing, comments attached to specific passages, revision comparisons, and public previews are left for later. The Render setup uses a free PostgreSQL database that expires after 30 days. The live link and reviewer notes are in `SUBMISSION.md`.
