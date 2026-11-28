# Schema

*(Living schema documentation — updated as each goal's models and migrations are added.)*

## Tables implemented so far

### `accounts_user` (Goal 1)

| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `BigAutoField` | Primary key |
| `email` | `EmailField(254)` | `UNIQUE`, `NOT NULL`, used as `USERNAME_FIELD` |
| `full_name` | `CharField(150)` | `NOT NULL` |
| `role` | `CharField(20)` | `NOT NULL`, indexed, choices: `editor`, `writer` (default `writer`) |
| `password` | `CharField(128)` | `NOT NULL`, Django PBKDF2/Argon2 hash |
| `is_active` | `BooleanField` | `NOT NULL`, default `True` |
| `is_staff` | `BooleanField` | `NOT NULL`, default `False` |
| `is_superuser` | `BooleanField` | `NOT NULL`, default `False` |
| `date_joined` | `DateTimeField` | `NOT NULL` |
| `last_login` | `DateTimeField` | Nullable |

### `editorial_section` (Goal 2)

| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `BigAutoField` | Primary key |
| `name` | `CharField(120)` | `UNIQUE`, `NOT NULL` |
| `description` | `TextField` | `NOT NULL` (blank allowed) |
| `owning_editor_id` | `ForeignKey(accounts_user)` | `ON DELETE PROTECT`, `NOT NULL` |
| `is_archived` | `BooleanField` | `NOT NULL`, indexed, default `False` |
| `archived_at` | `DateTimeField` | Nullable |
| `created_at` | `DateTimeField` | `NOT NULL` |
| `updated_at` | `DateTimeField` | `NOT NULL` |

### `editorial_sectionassignment` (Goal 5)

| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `BigAutoField` | Primary key |
| `section_id` | `ForeignKey(editorial_section)` | `ON DELETE CASCADE`, `NOT NULL` |
| `writer_id` | `ForeignKey(accounts_user)` | `ON DELETE CASCADE`, `NOT NULL` |
| `assigned_by_id` | `ForeignKey(accounts_user)` | `ON DELETE SET NULL`, nullable |
| `assigned_at` | `DateTimeField` | `NOT NULL` |

## Relationships (1:N vs. M:N)

- **One-to-Many:** `User (editor) → Section` (`owning_editor`, `PROTECT` so an active section cannot be orphaned by deleting its owning editor).
- **Many-to-Many:** `Section ↔ User (writer)` implemented via explicit join table `SectionAssignment` (`unique_section_writer_assignment` on `(section_id, writer_id)`) so we also capture `assigned_by` and `assigned_at`.

## Database vs. Application Constraints

- **Database-enforced:** Unique `email` on `accounts_user`; unique `name` on `editorial_section`; unique `(section_id, writer_id)` on `editorial_sectionassignment`; `NOT NULL` on required profile, role, and ownership fields; `PROTECT` FK on `owning_editor`.
- **Application-enforced:** `WriterSignupForm` hardcodes `role = Writer` on save so client-submitted role tampering cannot escalate privileges; `@editor_required` and `require_editor()` enforce editor-only endpoints; `editorial/services.py` verifies `owning_editor.is_editor`, `writer.is_writer`, and section visibility (`visible_sections_for` / `require_can_view_section`) because role-conditional business rules cannot be cleanly expressed as portable SQL check constraints across SQLite and PostgreSQL.

## Deliberate Denormalizations

*(None yet in Goal 1.)*

## What would break first at 100x the data

*(To be evaluated once full article, search, timeline, and dashboard queries are in place.)*
