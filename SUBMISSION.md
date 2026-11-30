# Submission

## Links

- **GitHub repository:** [raghav2310068/Busy_infotech_project](https://github.com/raghav2310068/Busy_infotech_project)
- **Live application:** [https://editorial-workflow-3zxz.onrender.com](https://editorial-workflow-3zxz.onrender.com)

## A note for the reviewer

- The app is hosted on Render's free tier, so it may take about a minute to wake after being idle.
- The hosted database has been seeded with the demo accounts and sample stories using `python manage.py seed_demo`. You can sign in with the credentials below. Public signup creates writer accounts; a superuser needs to set up the first editor. After that, two different editors must approve a writer's promotion.
- The Blueprint uses Render's free PostgreSQL plan, whose database expires after 30 days. For a long-running deployment, use a persistent database plan.
- Scheduled stories are not published automatically. Editors can see overdue alerts and publish stories from the workflow.

## Demo credentials

These demo credentials are public and intended only for reviewing the app. Please don’t reuse them for real accounts.

| Role   | Email                        | Password     |
| ------ | ---------------------------- | ------------ |
| Editor | `maya.editor@newsroom.test`  | `editor1234` |
| Editor | `omar.editor@newsroom.test`  | `editor1234` |
| Writer | `elena.writer@newsroom.test` | `writer1234` |
| Writer | `devon.writer@newsroom.test` | `writer1234` |

## Stack

| Layer    | What I used                                        | Why                                                                                                    |
| -------- | -------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| Frontend | Django templates, Tailwind CSS CDN, Chart.js       | Server-rendered screens with a small dashboard chart.                                                  |
| Backend  | Python, Django 6                                   | Authentication, role-based access, workflow rules, and server-rendered pages.                          |
| Database | PostgreSQL on Render; SQLite for local development | Persistent relational storage in deployment and a simple local setup.                                  |
| Hosting  | Render web service and Blueprint                   | Deploys the Django app, runs migrations, serves static files, and provides a database health endpoint. |

## Goal checklist

| #   | Goal                                      | Status | Notes                                                                       |
| --- | ----------------------------------------- | ------ | --------------------------------------------------------------------------- |
| 1   | User accounts and role-based access       | Done   | Email login; public signup creates writers.                                 |
| 2   | Newsroom sections and writer membership   | Done   | Editors manage sections and assign writers.                                 |
| 3   | Article drafting and editing              | Done   | Writers can draft in assigned sections; article assignees can collaborate.  |
| 4   | Editorial review and publishing lifecycle | Done   | Editors review, approve, schedule, publish, and unpublish.                  |
| 5   | Article collaboration                     | Done   | Up to two additional writers per article, separate from the primary author. |
| 6   | Article discovery                         | Done   | Server-side search, filtering, sorting, and pagination.                     |
| 7   | Bulk operations and calendar export       | Done   | Bulk scheduling/unpublishing and CSV export.                                |
| 8   | Dashboard                                 | Done   | Counts, breakdowns, and an eight-week publication chart.                    |
| 9   | Revisions and article history             | Done   | Revision workflow, comments, and append-only timeline.                      |
| 10  | Overdue schedule alerts                   | Done   | Editors can dismiss alerts for a specific schedule.                         |

## How much time did I spend?

I didn’t keep a reliable hour-by-hour log, so I can’t give an accurate total. I started on November 27 and aimed to finish by November 30. Along the way, I learned a lot about building and deploying a Django workflow app.
 
## What would you do next, with another 12 hours?

With another 12 hours, I’d add automatic publishing for scheduled stories, make first-editor setup smoother, and spend more time on accessibility and end-to-end checks.

## What are you least happy with in this codebase, and why?

The part I’d improve first is getting a new newsroom started. A superuser currently has to create the first editor through Django Admin; after that, the two-editor approval flow handles promotions. I’d also move the hosted database to a persistent plan so its data doesn’t expire with the free tier.
