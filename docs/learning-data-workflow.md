# Learning records and shared testing

Status: 23 November 2026. This document describes the current implementation and a proposed deployment path. A shared service has not been deployed.

## What currently exists

- `WorkspaceStore` persists personal profiles, sessions, courses, materials, original files, generated guides and submitted practice answers in SQLite. The default file is `.local/workspace.sqlite3`; `SMARTSTUDY_DB_PATH` can override it.
- Profiles now default to private. Owners can publish learning content through `/api/workspace/sharing`; the homepage lists published profiles directly using `/api/workspace/public/profiles`, and nested GET routes expose only published content. Cards open an in-page read-only workspace; there is no separate directory page. The anonymous reader has no write endpoints or personal submissions. Publication does not deploy or synchronize a service across developer machines.
- Workspace routes authenticate the session and check course ownership. Different personal accounts can use the same backend with separate course records. Developer machines running separate backends have separate databases.
- Course/material/exercise counts and saved answers in the personal workspace come from stored records. A saved answer is not necessarily graded: model feedback can require review or lack evidence.
- There is no learning-session timer, daily aggregation or validated mastery model. The old sidebar statistics, streak, ability charts and score cards have been removed. The demo report view explicitly states this gap and makes no report requests.
- The public `/api/reports/summary` and `/api/reports/trend` endpoints still return development examples, now labeled `seed_baseline`. They do not authenticate a learner or aggregate their records; do not use them as personal statistics.
- Deleting materials currently removes related answers. These are course workspace records, not an immutable lifetime learning history.

## GitHub and databases have separate jobs

| Environment | Code | User data | Who uses it |
| --- | --- | --- | --- |
| Local development | Each developer's checkout and branch | Each developer's local database | The developer and automated tests |
| Shared testing, proposed | A selected revision deployed to one test backend | A separate persistent test database | Teammates using one test URL and their own accounts |
| Production, proposed | A reviewed release | A separate production database | Actual learners |

Commit source, schema changes/migrations, configuration examples without secrets, and sanitized test fixtures. Keep real profiles, submissions, uploads, database files and credentials out of commits. The default `.local/` path is already ignored. An override inside the checkout needs its own ignore rule; overrides outside it are simpler. Ignoring a path does not remove files already tracked by Git.

Never synchronize a live SQLite file through Git or point several developer computers at a database file on a shared drive. Developers can have independent test records while using the same schema. No automatic merging of personal histories between local installations is implemented.

## Practical rollout

1. Continue local work with one database per developer. Run the existing isolation and persistence tests. Make database changes reproducible with versioned migrations before the schema begins to evolve; the current `CREATE TABLE IF NOT EXISTS` initialization does not migrate changed columns.
2. Select one team test machine/server and a specific code revision. Run one shared backend there and serve the frontend from the same address. Learners access that address; `127.0.0.1` on their own computer points to their own computer.
3. Configure a persistent database location outside the release checkout. For a small, single-server trial, existing SQLite can be retained initially, with load testing and backups. More simultaneous writes, multiple backend instances or wider deployment justify evaluating PostgreSQL. That migration requires replacing the SQLite-specific repository queries and adding migrations; changing a connection URL alone will not work.
4. Add explicit environment configuration for the test hostname and browser origin, HTTPS, session lifecycle and operational backups. The current backend intentionally accepts localhost hosts/origins only and rejects external origins. Merely changing `HOST` to `0.0.0.0` does not make this code ready for shared access. Test and production accounts, storage and credentials must be separate.
5. Verify with two personal accounts: each sees only its own courses and answers; one account can recover its records after backend restart and on a second browser after login. Verify a deployment preserves the database, and test restoring a backup. Do not depend on an individual browser's stored login list as the account database.

GitHub branches and pull requests can continue throughout these steps. Deploying a test revision does not require finishing development or publishing every branch.

## Proposed data layers for the shared workspace

Use one workspace database per environment, with records organized by account and course. The browser uses the workspace API. The API identifies the signed-in account from its session, then checks ownership before it reads or changes a course, file or learning record.

| Layer | Records and access |
| --- | --- |
| Account and sign-in | Give each account a stable internal ID and a unique login identifier. Store password hashes and session records here. Keep display names in profiles so students with the same name can register independently. Existing users can keep their current sign-in during migration. |
| Personal learning space | A course belongs to an account. Each upload, outline and saved answer belongs to a course or material. Record mastery and any future study events under the account that produced them. |
| Published profile | Use a separate public ID and an explicit sharing setting, private by default. Public reads return approved learning fields only and use separate read-only routes. Submissions, mastery and sign-in data stay private. The current switch publishes the entire profile's course content. Course-level publishing can be considered separately. |
| Course files | Keep original file metadata and ownership with the material. Continue storing the files with SQLite for a small trial. If originals move to persistent file storage later, authorize previews through the backend using the same rules as the related material. |

Put the shared test service and its database on one machine first. Use two test accounts to check private uploads, reuse of an outline after a new browser signs in, public reading after opt-in, and rejection of public writes. Verify that turning off sharing closes later reads of both the profile and its page previews.

For the main project's PostgreSQL migration, first rehearse on a copy of the SQLite data. Map course ownership and related records to stable internal account IDs, preserve public links for profiles selected for migration, and have users sign in again on the shared service. Verify record counts, course ownership, example outlines and source previews before switching over. The PostgreSQL service in `pptx-notes/docker-compose.yml` stores the separate note pipeline's records. The main workspace needs its own database and configuration.

## Reintroducing genuine learning metrics

First define and implement an authenticated aggregation contract, then connect the UI. Suggested definitions:

- **Today's practice:** count accepted submissions for the current owner within their selected timezone's day. Decide separately whether repeated submissions count and whether to show distinct questions. Keep a submission identifier to prevent transport retries from being counted twice.
- **Study duration:** record active learning intervals with visibility/idle handling and a documented inactivity cutoff; do not equate an open browser tab or AI generation duration with study time. Aggregate intervals without counting overlapping tabs twice.
- **Streak:** count consecutive local dates with a qualifying learning event. A new account starts without a fabricated history.
- **Accuracy:** include only questions with an established grading basis; show ungraded and review-needed submissions separately. Model feedback alone must not silently become a verified score.
- **Mastery/radar:** require a documented and evaluated measurement method. Correct answers must not automatically award arbitrary ability points.

Return an explicit unavailable/empty state when evidence is missing. All aggregates must filter by authenticated owner, not just a subject selector. If long-term history is required, specify retention and deletion behavior before separating learning events from mutable course data.

## References

- SQLite deployment guidance: https://www.sqlite.org/whentouse.html
- GitHub documentation on ignored and already tracked files: https://docs.github.com/en/get-started/git-basics/ignoring-files
