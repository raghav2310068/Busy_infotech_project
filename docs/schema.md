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

## Relationships (1:N vs. M:N)

*(To be expanded as `sections`, `articles`, `revisions`, `timeline_events`, and `comments` are added.)*

## Database vs. Application Constraints

- **Database-enforced:** Unique `email` on `accounts_user`; `NOT NULL` on required profile and role fields.
- **Application-enforced:** `WriterSignupForm` hardcodes `role = Writer` on save so client-submitted role tampering cannot escalate privileges; `@editor_required` and `require_editor()` enforce editor-only endpoints on the server.

## Deliberate Denormalizations

*(None yet in Goal 1.)*

## What would break first at 100x the data

*(To be evaluated once full article, search, timeline, and dashboard queries are in place.)*
