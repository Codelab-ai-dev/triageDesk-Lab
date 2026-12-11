# Ticket REST API

Base path: `/api/tickets/`. JSON only (`Content-Type: application/json`, no
browsable API). Implemented in `backend/tickets/` (`serializers.py`,
`views.py`, `urls.py`) and `backend/accounts/authentication.py`.

## Authentication

Every ticket endpoint requires a shared secret:

```
Authorization: Bearer <DJANGO_API_TOKEN>
```

- The token is the `DJANGO_API_TOKEN` environment variable. Django refuses to
  start without it or if it is shorter than 32 characters. Generate one with
  `docker run --rm python:3.12-slim python -c "import secrets; print(secrets.token_urlsafe(50))"`.
- It identifies the **SvelteKit server**, not a person. Browsers never call
  Django; the SvelteKit server holds the token and calls `http://backend:8000`
  over the Docker network (TD-007). Do not expose it to browser code.
- Compared with `hmac.compare_digest`; never logged or echoed.
- Missing header, another scheme, a malformed header or a wrong token all
  return `401` with `WWW-Authenticate: Bearer`.
- `/api/health/` and `/api/health/ready/` stay public.
- There are no per-user permissions yet: a valid token can do everything the
  API offers.

## Ticket object

```json
{
  "id": 1,
  "title": "Printer on fire",
  "description": "",
  "priority": "high",
  "status": "open",
  "assignee": 3,
  "assignee_username": "agent",
  "created_at": "2026-12-11T00:45:34.339783Z",
  "updated_at": "2026-12-11T00:45:34.339805Z"
}
```

`assignee` is the user id (or `null`); `assignee_username` is a read-only
convenience (or `null`) so clients need no second lookup.

## Endpoints

| Method | Path                | Purpose                  | Success |
|--------|---------------------|--------------------------|---------|
| GET    | `/api/tickets/`     | List all tickets         | 200, JSON array, newest first (`created_at`, then `id`, descending) |
| POST   | `/api/tickets/`     | Create                   | 201, the new ticket |
| GET    | `/api/tickets/{id}/`| Retrieve                 | 200 |
| PUT    | `/api/tickets/{id}/`| Update (`title` required)| 200, the updated ticket |
| PATCH  | `/api/tickets/{id}/`| Partial update           | 200, the updated ticket |
| DELETE | `/api/tickets/{id}/`| Not supported            | 405 |

Trailing slashes are required. Other method/path combinations (for example
`PUT /api/tickets/`) return `405`.

PUT note: omitted optional fields keep their current value; they are **not**
reset to defaults. Only `title` is mandatory.

## Writable fields and validation

| Field         | Rule |
|---------------|------|
| `title`       | Required on create and PUT. Surrounding whitespace is trimmed first; then non-blank and at most 200 characters (`Ticket.TITLE_MAX_LENGTH`). |
| `description` | Optional, default `""`. At most 5000 characters (`DESCRIPTION_MAX_LENGTH`). Stored as sent (not trimmed). `null` is rejected. |
| `priority`    | Optional, default `medium`. One of `low`, `medium`, `high`, `critical`. |
| `status`      | Optional, default `open`. One of `open`, `in_progress`, `resolved`, `closed`. On create it must be `open`; on update it must follow the transition table in [business-rules.md](business-rules.md). |
| `assignee`    | Optional, default `null`. Id of an **existing, active** user, or `null` to unassign. Unknown and inactive ids give the same error. In-progress tickets need one; see below. |

Read-only: `id`, `created_at`, `updated_at`, `assignee_username`. Sending
them, or any unknown key, is **rejected with 400** rather than ignored, so a
typo or forged value is visible. Consequence: clients must not send back a
whole ticket object unchanged; send only writable fields.

A request body that is not a JSON object, or is malformed JSON, returns 400;
a non-JSON content type returns 415.

## Workflow rules

Full requirements: [business-rules.md](business-rules.md). Summary:

- Status changes follow a fixed table: `open` -> `in_progress`/`closed`;
  `in_progress` -> `resolved`/`open`; `resolved` -> `closed`/`in_progress`;
  `closed` -> `open` only. Repeating the current status is a no-op.
- A new ticket must be `open`.
- Moving to `in_progress` requires an assignee (existing or sent in the same
  request); an `in_progress` ticket cannot be unassigned.
- A `closed` ticket is read-only except for reopening, which may change only
  `status`.

Violations are `400` with the usual `{field: [messages]}` shape and these
exact messages (several can appear together; they are checked only after
field-level validation passes, and the row is left unchanged):

| Field | Message |
|-------|---------|
| `status` | `Cannot change status from "open" to "resolved".` (names the actual pair) |
| `status` | `A new ticket must start as "open".` (create) |
| `assignee` | `An assignee is required to start work on a ticket.` |
| `assignee` | `A ticket in progress cannot be unassigned.` |
| each changed field | `A closed ticket cannot be edited. Reopen it first.` |
| each other changed field | `Only the status may change when reopening a ticket.` |

Updates lock the ticket row (`SELECT ... FOR UPDATE`) inside a transaction, so
rules are checked against the committed state even with concurrent writers.

## Errors

| Status | When |
|--------|------|
| 400 | Validation failure, unknown/read-only key, malformed JSON |
| 401 | Missing or invalid token |
| 404 | No ticket with that id |
| 405 | Method not supported on that path (including DELETE) |
| 415 | Content type is not JSON |

Validation errors use DRF's default shape, `{field: [messages]}`:

```json
{"title": ["This field may not be blank."], "priority": ["\"urgent\" is not a valid choice."]}
```

Other errors use `{"detail": "..."}`. Unknown/read-only keys are checked
first: if any are present only they are reported, and the remaining field
errors appear once they are removed.

## Examples

```sh
TOKEN=...   # DJANGO_API_TOKEN
BASE=http://127.0.0.1:8000/api/tickets/

# Create (201)
curl -s -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"title": "  Printer on fire ", "priority": "high"}' $BASE

# Partial update (200)
curl -s -X PATCH -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"status": "in_progress", "assignee": 3}' ${BASE}1/

# Rule violation (400): in_progress -> closed is not an allowed transition
curl -s -X PATCH -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"status": "closed"}' ${BASE}1/
# {"status":["Cannot change status from \"in_progress\" to \"closed\"."]}

# Invalid (400)
curl -s -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"title": " ", "priority": "urgent"}' $BASE
# {"title":["This field may not be blank."],"priority":["\"urgent\" is not a valid choice."]}
```

## Limitations

- No pagination, filtering, search or sorting options: the list returns every
  ticket (TD-008).
- No delete.
- Workflow rules are application-level only: writes that bypass the API
  (admin, shell, SQL) are not checked. No per-user permissions, no transition
  history. See business-rules.md, section 8.
- Single shared token, no per-user identity, no rotation mechanism and no
  rate limiting; the API must only be reachable from trusted servers.
- No optimistic concurrency: concurrent updates are serialised per ticket by a
  row lock and rules are re-checked, but a stale client is not detected, so
  field edits remain last-write-wins.
- No endpoint lists users, so clients cannot yet discover valid `assignee` ids.
