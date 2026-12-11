# Exercise 3 (timed, 45 minutes): Safe CSV export

**Format:** timed, 45 minutes, hard stop.
**Area:** backend only.

Read [`../README.md`](../README.md) first for how to start, the rules and how to
submit. Score yourself with [`../RUBRIC.md`](../RUBRIC.md).

## Fictional context

Quartz Bay Clinic (an invented clinic network) wants the weekly triage review
to happen in a spreadsheet. The operations lead asks for a button that
downloads all tickets as a CSV file. The security officer adds one condition:
opening the file in a spreadsheet application must never run a formula that an
outsider typed into a ticket.

## Requirements

Add one endpoint that returns every ticket as a CSV download.

## Acceptance criteria

1. `GET /api/tickets/export/` returns `200` with content type `text/csv` (a
   `charset=utf-8` parameter is fine) and a `Content-Disposition` header that
   makes it an attachment with the file name `tickets.csv`.
2. The first row is the header, exactly:
   `id,title,description,priority,status,assignee_username,created_at`.
3. Each following row is one ticket, in the same order as `GET /api/tickets/`.
   `assignee_username` is empty when the ticket is unassigned. `created_at` is in
   the same ISO 8601 format the ticket API returns. With no tickets, only the
   header is returned.
4. The output is valid CSV with `,` as delimiter, `"` quoting and `\r\n` row
   endings. Fields that contain commas, double quotes or line breaks (and are
   not changed by criterion 5) round-trip exactly: parsing the response with a standard CSV parser gives back the
   original title and description.
5. Formula injection is neutralised. Any text field (`title`, `description`,
   `assignee_username`) whose first character is `=`, `+`, `-`, `@`, a tab or a
   carriage return is written with a single quote `'` prepended, so that the
   cell cannot be read as a formula. Values that do not start with those
   characters are written unchanged. The check is on the stored value, not the
   trimmed one.
6. Unicode is preserved (for example accented letters and emoji), encoded as UTF-8.
7. Missing or wrong token gives `401` with `WWW-Authenticate: Bearer`. Only
   `GET` is supported; other methods on the path do not succeed (`405`).
8. The existing ticket endpoints behave exactly as before, including
   `GET /api/tickets/{id}/` and the list.
9. The number of database queries does not grow with the number of tickets (a
   test asserts it).
10. Tests cover every criterion above, including at least four formula-injection
    cases (each trigger character, a value that merely contains one later in
    the string, and an assignee username that starts with a trigger character).
    Existing tests pass unchanged.
11. `docs/api.md` has a short section for the endpoint that also states the
    formula-escaping rule and its limits.

## Constraints

- Docker only. No new dependencies and no lock-file changes.
- No database schema change and no migration.
- Do not change settings, Compose files, CI or existing tests.
- Backend only; leave `frontend/` alone.
- `ruff` must pass.

## Deliverables

- Code, tests and the `docs/api.md` update on branch `challenge/<name>`.
- A pull request in the format described in [`../README.md`](../README.md),
  with real verification evidence, a self-assessment and Limitations, delivered
  inside the 45 minutes.

## Out of scope

Filtering, search, sorting, pagination or column selection; streaming or very
large exports; other file formats; a download button or any frontend change;
background jobs; changes to the ticket model or to ticket behavior.
