# Plan

## How we broke the work into sessions

Rather than building everything at once, we split the 10 mandatory goals into incremental, testable vertical slices (each committed separately with documentation updates):

1. **Foundation & Goal 1 (Accounts and roles):** Git initialization, Django project scaffolding, custom email-authenticated `User` model (`editor` / `writer` roles), server-side permission guards, login/signup/logout views, and `seed_demo` command.
2. **Goals 2 & 5 (Sections and writer assignments):** `Section` and `SectionAssignment` models, archive/restore workflow, writer assignment management, writer "My Sections" and "My Articles" views.
3. **Goals 3, 4 & 9 (Articles, lifecycle state machine, revisions, immutable timeline):** `Article`, `ArticleRevision`, `ArticleEvent`, and `ArticleComment` models; `@transaction.atomic` service layer enforcing transitions, non-self-approval, auto-revert on editing approved/scheduled content, post-publish revisions, and append-only audit timeline.
4. **Goal 6 (Finding articles):** Server-side search across title/body, filters (section, status, author), sorting, and pagination scoped by viewer role.
5. **Goal 7 (Bulk actions and CSV export):** Multi-select bulk schedule and bulk unpublish returning per-article success/failure reasons, plus editorial calendar CSV export.
6. **Goals 8 & 10 (Dashboard & overdue publish alerts):** Headline counts, status/section breakdowns, 8-week published chart via Chart.js, and overdue alert badge + per-schedule dismissal tracking.
7. **Deployment & final review:** Rich demo seed data covering all 10 goals, end-to-end verification, free-tier deployment (Render + PostgreSQL), and final `SUBMISSION.md` / `docs/*.md` polish.

## Build order and why

1. **Accounts and roles first:** Every later feature depends on knowing who the actor is (`editor` vs. `writer`) and enforcing authorization on the server before exposing UI.
2. **Sections & assignments next:** Articles cannot exist without a section, and writer visibility/creation permissions depend directly on `SectionAssignment`.
3. **Core article lifecycle + timeline + revisions together:** State transitions and the immutable timeline must be coupled inside the same atomic service functions so no status change or revision ever happens without an audit record.
4. **Search, bulk actions, dashboard, and overdue alerts last:** Querying, batching, aggregating, and alerting sit cleanly on top of a verified data model.

## Estimated vs. actual time

*(Updated progressively as sessions complete.)*

- **Session 1 (Foundation + Goal 1):** Estimated ~1.5h — Complete (`accounts` app, custom email `User`, server-side role guards, 5 passing tests).
- **Session 2 (Goals 2 & 5 — Sections & Assignments):** Estimated ~1.5h — Complete (`Section` & `SectionAssignment`, archive/restore, writer visibility scoping, section/assignment tests).

## What was cut when running short

*(None so far — focusing strictly on the 10 mandatory goals before considering any stretch ideas.)*
