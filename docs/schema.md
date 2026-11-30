# Schema

This page covers the tables the application defines. Django also creates its usual authentication, admin log, session, and migration tables. The custom user keeps Django's password, login, staff, active, superuser, date-joined, group, and permission fields, while replacing the username and first/last-name fields.

## Application tables

### `accounts_user`

- `id`: `BigAutoField` primary key.
- `email`: unique `EmailField(254)`, required; authentication identifier.
- `full_name`: required `CharField(150)`.
- `role`: indexed `CharField(20)` with `writer`, `editor`, and `admin` choices; defaults to writer.
- Django inherited auth fields: hashed `password`, nullable `last_login`, `is_superuser`, `is_staff`, `is_active`, and `date_joined`.
- Django inherited relations: many-to-many groups and permissions, through Django-created join tables.

### `accounts_editorpromotionrequest`

- `id`: primary key; `writer_id` and `requested_by_id`: user foreign keys. The requester must be an editor and target must be a writer (service-enforced).
- `status`: indexed `pending` or `approved`; `created_at`; nullable `approved_at`.
- A conditional unique constraint allows at most one pending request per writer. The requester's approval is recorded as the first approval.

### `accounts_editorpromotionapproval`

- `id`: primary key; `promotion_request_id` and `editor_id` foreign keys; `approved_at` timestamp.
- Unique `(promotion_request_id, editor_id)` prevents duplicate approvals by one editor. Promotion requires two distinct editor rows; the requester cannot cast the second approval.

### `accounts_notification`

- `id`: primary key; `recipient_id` user FK; `message`; optional internal `url`; `created_at`; nullable indexed `read_at`.
- Used for article assignment and editor promotion notices. Each user sees only their own notifications.

### `editorial_section`

- `id`: `BigAutoField` primary key; `name`: unique `CharField(120)`; `description`: blankable `TextField`.
- `owning_editor_id`: required user FK with `PROTECT` deletion and editor-only form/service validation.
- `is_archived`: indexed boolean, default false; `archived_at`: nullable datetime.
- `created_at`, `updated_at`: datetimes.

### `editorial_sectionassignment`

- `id`: `BigAutoField`; `section_id`: section FK with cascade; `writer_id`: user FK with cascade; `assigned_by_id`: nullable user FK with `SET_NULL`; `assigned_at`: datetime.
- Database unique constraint on `(section_id, writer_id)`; role validation is application-enforced.
- This explicit join table implements the section↔writer many-to-many relation and records who assigned the writer and when.

### `editorial_article`

- `id`: `BigAutoField`; required `section_id` FK (`PROTECT`); required `author_id` FK (`PROTECT`).
- `title`: `CharField(255)`; `body`: `TextField`.
- Indexed `status`: `CharField(20)` (`draft`, `in_review`, `approved`, `scheduled`, `published`).
- Nullable indexed `scheduled_for` and `published_at` datetimes.
- Nullable `approved_by_id` user FK (`SET_NULL`) and `approved_at` datetime.
- `created_at`, indexed `updated_at` datetimes.
- `assigned_writers`: many-to-many to users through `editorial_articlewriterassignment`; the `author_id` is a separate primary attribution and does not count as an additional assignee.

### `editorial_articlewriterassignment`

- `id`: `BigAutoField`; `article_id`: article FK (`CASCADE`); `writer_id`: user FK (`PROTECT`); nullable `assigned_by_id` user FK (`SET_NULL`).
- `slot`: positive small integer constrained to `1` or `2`; `assigned_at`: datetime.
- Unique constraints on `(article_id, writer_id)` and `(article_id, slot)`. The slot check plus per-article slot uniqueness enforce no more than two additional writers at the database level.
- The application only permits an editor to assign a writer already assigned to the article's section. Assigned writers can edit/submit unpublished content; they cannot approve or publish.

### `editorial_articlerevision`

- `id`: `BigAutoField`; `article_id` FK (`CASCADE`); `revision_number`: positive integer, unique per article; `created_by_id` user FK (`PROTECT`).
- Snapshot fields: `title`, `body`, indexed `status`, nullable `scheduled_for`, `published_at`, `approved_by_id` (`SET_NULL`), and `approved_at`.
- `created_at`, `updated_at` datetimes. Revision rows have their own lifecycle; publishing a revision copies its content to the article.

### `editorial_articleevent`

- `id`: `BigAutoField`; required `article_id` FK (`CASCADE`); nullable `revision_id` FK (`CASCADE`); required `actor_id` FK (`PROTECT`).
- `event_type`, `old_status`, `new_status`, `note`, and indexed `created_at` record creation, edits, transitions, and revision activity.
- Model and queryset protections prevent application-level updates/deletes; Django admin is read-only.

### `editorial_articlecomment`

- `id`: `BigAutoField`; required `article_id` FK (`CASCADE`), `author_id` FK (`PROTECT`), `body`, indexed `created_at`.
- Model and queryset protections prevent application-level updates/deletes; Django admin is read-only.

### `editorial_overduealertdismissal`

- `id`: `BigAutoField`; `article_id` FK (`CASCADE`); `scheduled_for` datetime snapshot; nullable `dismissed_by_id` user FK (`SET_NULL`); `dismissed_at` datetime.
- Unique database constraint on `(article_id, scheduled_for)` makes dismissal specific to one schedule. A new schedule timestamp can alert again.

## Relationships

- A user may own many sections; each section has one owning editor.
- Sections and writers are many-to-many through `SectionAssignment`.
- A section has many articles; an author has many articles.
- Each article has a primary author and up to two additional writers through `ArticleWriterAssignment`.
- Articles have many revisions, events, comments, and schedule-specific dismissals.
- Users can author many revisions, events, comments, and dismissals.
- Users receive notifications and can request or approve editor promotions; each promotion stores its distinct editor approvals.

## Constraint placement

Database constraints include primary keys, unique email and section name, unique section/writer assignment, unique article/writer assignment, unique article/assignee-slot plus the two-slot check constraint, unique revision number per article, unique dismissal per article/schedule, unique editor approval per request, one pending promotion per writer, foreign keys, and required/nullability constraints. Role rules, visibility, two-distinct-editor promotion quorum, non-self-approval, legal lifecycle transitions, future schedule validation, and append-only history are enforced in forms, views, and domain services/model methods. The limit of two additional article writers is also database-enforced by the two valid slot numbers. SQLite/PostgreSQL do not receive portable database constraints for the other role-dependent rules.

The schema does not intentionally duplicate data. Dashboard figures and overdue counts come from the current article rows; each alert dismissal is stored separately against the schedule it belongs to.

## If the dataset grows 100×

The first areas to watch would be full-body `icontains` search, dashboard aggregation, timeline reads, and the overdue count shown in editor navigation. If measurements show these queries slowing down, PostgreSQL full-text search, targeted composite indexes, query profiling, or cached dashboard results are possible next steps. Lists currently show 20 items per page.
