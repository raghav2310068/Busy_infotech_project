# Submission

## Links

- **GitHub repository:** [raghav2310068/Busy_infotech_project](https://github.com/raghav2310068/Busy_infotech_project)
- **Live application:** [https://editorial-workflow-3zxz.onrender.com](https://editorial-workflow-3zxz.onrender.com)

## Notes for the reviewer

- The web service uses Render's free tier and may take up to a minute to wake after inactivity.
- The hosted database has been seeded with the demo accounts and sample articles using `python manage.py seed_demo`. The credentials below are available on the hosted site. Public signup creates writer accounts only; the first editor must be provisioned by a superuser. After that, writer promotions require approval from two distinct editors.
- The Render Blueprint uses Render's free PostgreSQL tier, which expires after 30 days. Use a persistent paid database for long-term data retention.
- Scheduled publication is manual: editors receive overdue alerts and publish articles from the workflow.

## Demo credentials

These are development/demo credentials and must not be reused for real accounts.

| Role | Email | Password |
|------|-------|----------|
| Editor | `maya.editor@newsroom.test` | `editor1234` |
| Editor | `omar.editor@newsroom.test` | `editor1234` |
| Writer | `elena.writer@newsroom.test` | `writer1234` |
| Writer | `devon.writer@newsroom.test` | `writer1234` |

## Stack

| Layer | What you used | Why |
|-------|---------------|-----|
| Frontend | Django templates, Tailwind CSS CDN, Chart.js | Server-rendered screens with a small dashboard chart. |
| Backend | Python, Django 6 | Authentication, role-based access, workflow rules, and server-rendered pages. |
| Database | PostgreSQL on Render; SQLite for local development | Persistent relational storage in deployment and a simple local setup. |
| Hosting | Render web service and Blueprint | Deploys the Django app, runs migrations, serves static files, and provides a database health endpoint. |

## Goal checklist

| # | Goal | Status | Notes |
|---|------|--------|-------|
| 1 | User accounts and role-based access | Done | Email login; public signup creates writers. |
| 2 | Newsroom sections and writer membership | Done | Editors manage sections and assign writers. |
| 3 | Article drafting and editing | Done | Writers can draft in assigned sections; article assignees can collaborate. |
| 4 | Editorial review and publishing lifecycle | Done | Editors review, approve, schedule, publish, and unpublish. |
| 5 | Article collaboration | Done | Up to two additional writers per article, separate from the primary author. |
| 6 | Article discovery | Done | Server-side search, filtering, sorting, and pagination. |
| 7 | Bulk operations and calendar export | Done | Bulk scheduling/unpublishing and CSV export. |
| 8 | Dashboard | Done | Counts, breakdowns, and an eight-week publication chart. |
| 9 | Revisions and article history | Done | Revision workflow, comments, and append-only timeline. |
| 10 | Overdue schedule alerts | Done | Editors can dismiss alerts for a specific schedule. |

## How much time did you actually spend?

I believe that amount of time i invested in this project is not the factor that i keep the track of. I started working on the project on 27th November, learned new things and tried finishing it by 30th November,27.
I also gained relevant development knowledge while creating this project. 
 
## What would you do next, with another 12 hours?

I would add an automated publishing worker, improve the initial editor provisioning flow, and spend more time on accessibility and end-to-end production checks.

## What are you least happy with in this codebase, and why?

A brand-new deployment still needs its first editor or superuser provisioned outside public signup. The two-editor promotion flow handles later promotions, but the bootstrap step is still manual. The free hosting database also limits how long the deployed data can be retained.
