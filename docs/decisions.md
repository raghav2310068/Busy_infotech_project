# Decisions

This page explains a few choices that shaped the app and why they fit the newsroom workflow.

## 1. Render pages with Django

- **Decision:** Use Django templates and regular form submissions, with a little JavaScript for the dashboard chart.
- **Alternative considered:** A separate API and React app.
- **Reason:** Most newsroom tasks are forms and lists. Keeping page rendering, validation, and access checks together makes the app simpler to build and deploy.

## 2. Let people sign in with email

- **Decision:** Use `accounts.User`, with email as the login and an explicit writer, editor, or admin role.
- **Alternative considered:** Django's default username model or inferring roles from unrelated account flags.
- **Reason:** Email sign-in and clear newsroom roles are central to the workflow. Choosing a custom user model before the first migration also avoided a risky account-model change later.

## 3. Use SQLite locally and PostgreSQL through `DATABASE_URL`

- **Decision:** Use SQLite for local development and PostgreSQL when `DATABASE_URL` is set.
- **Alternative considered:** Requiring every developer to run PostgreSQL locally.
- **Reason:** SQLite keeps local setup quick, while PostgreSQL is used for the Render deployment.

## 4. Model assignments as an explicit join table

- **Decision:** Store section membership in `SectionAssignment`, including who made the assignment and when.
- **Alternative considered:** A plain many-to-many field.
- **Reason:** The app needs assignment history and a database rule against duplicate memberships.

## 5. Put lifecycle rules in transactional domain services

- **Decision:** Handle workflow changes in transactional service functions that check permissions, validate transitions, update the article, and write its timeline event together.
- **Alternative considered:** Scattering checks across views or relying on which buttons a template displays.
- **Reason:** Every route, including bulk actions, must follow the same rules. A state change and its history should be saved as one operation.

## 6. Keep post-publication revisions as separate snapshots

- **Decision:** Give each post-publication revision its own snapshot and workflow. Copy its title and body to the live article only when the revision is published.
- **Alternative considered:** Changing the live story as soon as someone starts a revision.
- **Reason:** Readers continue to see the published version while a correction is under review.

## 7. Separate site administration from editorial permissions

- **Decision:** Keep superusers in the `admin` role, separate from `editor`. Editor-only routes require the editor role.
- **Reason:** Managing the site should not automatically grant authority over newsroom stories. A superuser creates the first editor through Django Admin.

## 8. Scope an overdue dismissal to a schedule timestamp

- **Decision:** Record an alert dismissal against both the article and its scheduled time.
- **Alternative considered:** A permanent `is_dismissed` flag on the article.
- **Reason:** Dismissing one overdue schedule should not hide an alert if that story is scheduled again later.

## 9. Separate section membership from article collaboration, with two additional writer slots

- **Decision:** Keep section membership and article collaboration separate. Editors can assign up to two additional section writers to a story; the primary author has a separate slot. Assigned co-writers can edit and submit the story.
- **Alternative considered:** Giving every section writer editing access to every story, or counting the primary author toward the two co-writer slots.
- **Reason:** Section membership lets writers see work in their section and start drafts. Story assignments let an editor invite specific people to collaborate without widening access to every article.
