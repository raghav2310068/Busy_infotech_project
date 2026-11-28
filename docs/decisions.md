# Decisions

These decisions are based on the implementation and the commit history available in this repository.

## 1. Keep the application server-rendered

- **Chose:** Django templates with ordinary form submissions; use small amounts of JavaScript for the chart.
- **Rejected:** A separate API and React application.
- **Why:** The workflow is form-oriented, and keeping views, authorization, validation, and templates together avoids a second client-side data and deployment layer.

## 2. Use a custom email-authenticated user model

- **Chose:** `accounts.User`, email as the login identifier, and a role field for writer/editor/admin.
- **Rejected:** The default username model and role inference from unrelated flags.
- **Why:** Email login and server-enforced newsroom roles are core requirements. The custom user was introduced before the first migration, avoiding a later auth-model swap.

## 3. Use SQLite locally and PostgreSQL through `DATABASE_URL`

- **Chose:** SQLite as the no-configuration local default and PostgreSQL when a PostgreSQL URL is provided.
- **Rejected:** Requiring a local PostgreSQL service for development.
- **Why:** This permits local development with the included database while retaining a production database option. Hosting has not yet been configured.

## 4. Model assignments as an explicit join table

- **Chose:** `SectionAssignment` with `assigned_by`, `assigned_at`, and a unique section/writer constraint.
- **Rejected:** A plain many-to-many field without assignment metadata.
- **Why:** The relationship needs assignment attribution and must prevent duplicate assignments.

## 5. Put lifecycle rules in transactional domain services

- **Chose:** Service functions that authorize actors, validate transitions, update article state, and write timeline events within database transactions.
- **Rejected:** Relying on template controls or scattered view-only checks.
- **Why:** The same rules must apply to all request paths, including bulk actions, and state changes must not persist without corresponding history.

## 6. Keep post-publication revisions as separate snapshots

- **Chose:** A revision row with its own lifecycle; copy its title/body to the published article only when the revision is published.
- **Rejected:** Editing the live article in place when a revision is opened.
- **Why:** The live copy stays unchanged while a correction is reviewed.

## 7. Separate site administration from editorial permissions (reversed)

- **Initially chose:** The first account implementation defaulted Django superusers to the editor role.
- **Later reversed:** The current model gives superusers the distinct `admin` role; editor-only routes check the editor role and reject admins.
- **Why:** Site administration should not implicitly grant newsroom workflow authority. The initial commit and current model/migration provide evidence of this change.

## 8. Scope an overdue dismissal to a schedule timestamp

- **Chose:** Store dismissal against the article and the schedule timestamp, with a database uniqueness constraint on that pair.
- **Rejected:** A single permanent `is_dismissed` flag on an article.
- **Why:** Dismissing one overdue occurrence must not hide a later overdue schedule.

## 9. Separate section membership from article collaboration, with two additional writer slots

- **Chose:** Keep section membership in `SectionAssignment`; represent article collaboration with `ArticleWriterAssignment` and two database-constrained slots. The primary author remains separate. Only editors may add eligible section writers, and direct assignees gain editing and submission permission.
- **Rejected:** Treating every section writer as an article editor, or treating the primary author as one of the two additional assignees.
- **Why:** Section membership supports visibility and draft creation, while the editor can delegate editing on a specific story. Separating these responsibilities makes the permissions understandable and keeps each article to at most two additional collaborators.
