# Exercise 2 (timed, 60 minutes): Ticket comments

**Format:** timed, 60 minutes, hard stop.
**Area:** backend only.

Read [`../README.md`](../README.md) first for how to start, the rules and how to
submit. Score yourself with [`../RUBRIC.md`](../RUBRIC.md).

## Fictional context

Harbor & Pine Ferries (an invented ferry operator) triages passenger requests
in TriageDesk. Agents need to discuss a ticket without rewriting its
description: a short running thread of **comments** under each ticket. The
frontend team will build the screen later; today they need the API.

## Requirements

Add a comments sub-resource to tickets.

- A comment belongs to exactly one ticket and has an author name, a body and a
  creation time.
- Comments are created and listed through a nested path under a ticket.
- The shared Bearer token is the only credential; the API has no user identity,
  so the author is a name sent by the client.

## Acceptance criteria

1. `POST /api/tickets/{id}/comments/` creates a comment and returns `201` with
   the comment as JSON: `id`, `ticket` (the ticket id), `author`, `body`,
   `created_at`.
2. `GET /api/tickets/{id}/comments/` returns `200` with a JSON array of that
   ticket's comments only, oldest first (`created_at`, then `id`, ascending).
   A ticket with no comments returns `[]`.
3. `author` is required, trimmed, not blank and at most 100 characters. `body` is
   required, not blank after trimming, and at most 2000 characters. Violations
   give `400` with an error keyed by the field name.
4. `ticket`, `id` and `created_at` are read-only. Sending them, or any unknown
   key, gives `400`, like the ticket endpoints do.
5. An unknown ticket id gives `404` for both `GET` and `POST`, and no comment is
   created.
6. Missing or wrong token gives `401` with `WWW-Authenticate: Bearer` on both
   methods, as for tickets. Health endpoints stay public.
7. Comments cannot be edited or deleted through the API: `PUT`, `PATCH` and
   `DELETE` on the collection path, and any request on a comment-detail path,
   do not succeed (`404` or `405`).
8. Deleting a ticket in the database (for example through the ORM) deletes its
   comments, and a comment cannot exist without a valid ticket or with a blank
   body, even when written without going through the API. At least one test
   proves a rule at database level.
9. Creating a comment does not change the ticket's own fields.
10. The list of comments uses a constant number of queries regardless of how many
    comments the ticket has (a test asserts the query count).
11. `makemigrations --check --dry-run` reports no changes, and the migration
    applies on a database that already holds tickets.
12. New tests cover every criterion above, including at least five failure
    cases. Existing tests pass unchanged.
13. `docs/api.md` documents the endpoints, fields, errors and limits.

## Constraints

- Docker only. No new dependencies and no lock-file changes.
- Do not change settings, Compose files, CI or existing tests.
- Backend only; leave `frontend/` alone.
- Follow the project's existing style; `ruff` must pass.

## Deliverables

- Code, migration, tests and the `docs/api.md` update on branch
  `challenge/<name>`.
- A pull request in the format described in [`../README.md`](../README.md),
  with real verification evidence, a self-assessment and Limitations, delivered
  inside the 60 minutes.

## Out of scope

Editing or deleting comments; pagination, filtering or sorting options on the
comment list; per-user identity, permissions or notifications; attachments,
mentions or formatting; counting comments on the ticket list; a user interface;
status-transition rules; changes to ticket behavior.
