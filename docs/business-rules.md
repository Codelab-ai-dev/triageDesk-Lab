# Business rules: ticket workflow and validation (TD-009)

These are the practice requirements for how a ticket may change. They are
enforced **server-side** by the API; clients may mirror them for UX but are
never trusted. Code: `backend/tickets/rules.py` (pure rules),
`backend/tickets/serializers.py` (applies them), `backend/tickets/views.py`
(locking). Contract and error shapes: [api.md](api.md).

## 1. Status transitions

Statuses: `open`, `in_progress`, `resolved`, `closed`.

| From \ To       | `open`        | `in_progress` | `resolved` | `closed` |
|-----------------|---------------|---------------|------------|----------|
| **`open`**        | no-op         | allowed       | denied     | allowed (duplicate / won't fix) |
| **`in_progress`** | allowed (back to the queue) | no-op | allowed | denied |
| **`resolved`**    | denied        | allowed (reopen: the fix did not work) | no-op | allowed |
| **`closed`**      | allowed (reopen) | denied     | denied     | no-op |

```mermaid
stateDiagram-v2
    [*] --> open: create (always open)
    open --> in_progress: needs assignee
    open --> closed
    in_progress --> resolved
    in_progress --> open
    resolved --> closed
    resolved --> in_progress: needs assignee
    closed --> open: reopen
```

- Setting a ticket to the status it already has is a **no-op** and is allowed
  (so `PUT` with an unchanged status works).
- Every other (from, to) pair is rejected with 400.
- The table is the single source of truth (`ALLOWED_TRANSITIONS` in
  `rules.py`); a test checks all 16 pairs against it.

## 2. Creation

A new ticket always starts `open`. Sending `"status": "open"` is accepted;
any other status on create is rejected. Because a new ticket cannot be
`in_progress`, it can never be created already "started".

## 3. Assignment

1. **Starting work needs an assignee.** A request that moves a ticket to
   `in_progress` (from `open` or `resolved`) must leave it with an assignee:
   either already set, or provided in the same request.
2. **No unassigning while in progress.** A request that sets `assignee` to
   `null` on a ticket that is, and stays, `in_progress` is rejected. To
   unassign, move the ticket back to `open` in the same request (or earlier).
3. **Assignees must be active users.** Unknown and inactive ids are rejected
   (unchanged from TD-006).
4. Unassigning is otherwise free: on `open`, `resolved` (and in the same
   request that moves `in_progress` to another status).
5. A ticket that is already `in_progress` with no assignee (its assignee was
   deleted: `SET_NULL`) is not blocked from unrelated edits. The rules only
   reject requests that *start* work without an assignee or *remove* one.

## 4. Closed tickets

A `closed` ticket is read-only except for the reopen transition
(`closed` -> `open`).

- Any request that would change `title`, `description`, `priority` or
  `assignee` of a closed ticket is rejected.
- **Reopening changes only `status`.** A request with `"status": "open"` on a
  closed ticket that also changes any other field is rejected; reopen first,
  then edit in a second request. (Rationale: reopening is a deliberate,
  auditable act, and a combined request makes it unclear which rule applies.)
- "Change" means the value differs from the stored one. A `PUT` that repeats
  the current values of the other fields is not a change, so
  `PUT {"title": <same>, "status": "open"}` reopens.
- A request that repeats the current values and leaves status `closed` is a
  no-op and succeeds.

## 5. Error format

All rule violations are `400` with DRF field errors (`{field: [message]}`),
the same shape as other validation errors. Messages are stable:

| Rule | Field | Message |
|------|-------|---------|
| Transition not in table | `status` | `Cannot change status from "<from>" to "<to>".` |
| Create with non-open status | `status` | `A new ticket must start as "open".` |
| Start work without assignee | `assignee` | `An assignee is required to start work on a ticket.` |
| Unassign while in progress | `assignee` | `A ticket in progress cannot be unassigned.` |
| Edit closed ticket | each changed field | `A closed ticket cannot be edited. Reopen it first.` |
| Reopen with other changes | each other changed field | `Only the status may change when reopening a ticket.` |

Several violations in one request are reported together. Field-level
validation (choices, active assignee, lengths) runs first; rule checks run
only when the individual fields are valid.

## 6. Why in the application, not in the database

The transition and closed-ticket rules depend on the **previous** state, which
a `CHECK` constraint cannot see. The value constraints from TD-004 stay as the
last line of defence for what a row may contain; the workflow rules live in
the API layer. Writes that bypass the API (admin, shell, raw SQL) are not
checked by them.

## 7. Concurrency

Rules are validated against the committed current state. Updates run in one
transaction and re-read the ticket with `SELECT ... FOR UPDATE`, so two
simultaneous updates are serialised: the second validates against the result
of the first (for example, two requests both trying `open` -> `in_progress`
and `open` -> `closed`: the loser sees the new status and is judged against
it). The lock covers the ticket row only. Clients still have no way to detect
that their view was stale (no ETag / version field): a valid-but-surprising
change from a stale client is accepted.

## 8. Out of scope

- Per-user permissions (who may close, who may reassign): the API still uses
  one shared token.
- History / audit log of transitions and timestamps such as `resolved_at`.
- Auto-assignment, SLAs, notifications.
- Deleting tickets (still not supported).
- Optimistic concurrency (versions / `If-Match`).
- Rules for bulk operations (there are none).
