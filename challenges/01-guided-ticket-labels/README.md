# Exercise 1 (guided): Ticket labels

**Format:** guided, about 90 minutes, not strictly timed. Work through the
steps in order and stop at each checkpoint to verify.
**Area:** backend only (model, migration, serializer, tests, API docs).

Read [`../README.md`](../README.md) first for how to start, the rules and how to
submit. Score yourself with [`../RUBRIC.md`](../RUBRIC.md).

## Fictional context

Northwind Lantern Co. (an invented lantern retailer) runs its support desk on
TriageDesk. Agents want to mark tickets with short free-form **labels** such as
`refund`, `shipping-delay` or `vip`, so the team can later group and report on
them. Searching and filtering by label is a different, later project and is not
part of this exercise. Today the requirement is only to store labels and show
them in the API.

## Requirements

Add labels to tickets end to end in the backend.

- A ticket has an ordered list of labels. A new ticket has none.
- Clients read labels in the ticket JSON as a field named `labels`, an array of
  strings.
- Clients set labels through the same create, `PUT` and `PATCH` requests that
  already exist. A write replaces the whole list.
- Labels are normalised and validated before they are stored (see criteria).
- The rules that protect data integrity also exist in PostgreSQL, like the
  other ticket rules.

## Acceptance criteria

1. `GET /api/tickets/` and `GET /api/tickets/{id}/` include `labels`, an array
   of strings. An existing ticket created before the change returns `[]`.
2. `POST /api/tickets/` without `labels` creates a ticket with `labels: []`.
3. `POST` and `PUT`/`PATCH` accept `labels` as an array of strings and return
   the stored result. A write replaces the whole list; `PATCH` without
   `labels` leaves them unchanged; `PUT` without `labels` also leaves them
   unchanged (same rule as the other optional fields).
4. Each label is trimmed and lower-cased before storage, so `"  VIP "` is
   stored as `"vip"`.
5. After normalisation a label is 1 to 30 characters and contains only
   lower-case ASCII letters, digits and hyphens, and does not start or end with
   a hyphen. Anything else gives `400` with an error on `labels`.
6. A ticket has at most 5 labels. Six labels give `400`.
7. Duplicates after normalisation are collapsed; the first occurrence keeps its
   position (`["VIP", "refund", "vip"]` is stored as `["vip", "refund"]`). The
   limit in criterion 6 applies to the count after collapsing.
8. `labels` must be an array of strings: `null`, a bare string, an object, or an
   array containing a non-string gives `400`. An empty array is valid and clears
   the labels.
9. A schema migration is created by `makemigrations` and applies cleanly to a
   database that already holds tickets. `makemigrations --check --dry-run`
   reports no changes afterwards.
10. At least one rule that is about integrity, not formatting, is also enforced
    by PostgreSQL, and a test shows a direct write that bypasses the serializer
    is rejected (for example through the ORM with `full_clean()` skipped).
    Choose and justify which rule in your pull request.
11. Existing tests still pass and are unchanged. New tests cover every
    criterion above, including at least four failure cases.
12. `docs/api.md` documents the field, its rules and its limits.

## Steps and checkpoints

Do these in order. The hints describe approaches and questions to answer, not
code.

### Step 1: Read before you write (10 min)

Read the ticket model, serializer and view, the existing tests and
`docs/api.md`. Find out how unknown keys, `PUT` omissions and constraint names
are handled today.

*Hint:* the way existing optional fields (`description`, `priority`) behave on
`PUT` is the behavior criterion 3 asks you to copy.

*Checkpoint 1:* with the stack up, `manage.py test` passes on your branch before
any change. Note the test count; you will compare it at the end.

### Step 2: Choose a storage design (10 min)

Decide how to store an ordered list of at most 5 short strings. Realistic
options are a PostgreSQL array column, a JSON column, or a separate related
table. Write two or three lines in your notes (they go in the pull request)
comparing them for this problem: how order is kept, which database rules each
makes possible, and what each costs later when someone has to filter by label.

*Hint:* ask which option lets PostgreSQL itself reject an over-long list or a
bad element, and which option makes that awkward. There is no single correct
answer; an unjustified one scores lower.

*Checkpoint 2:* you can say in one sentence why you chose it and what its main
downside is.

### Step 3: Model and migration (15 min)

Add the field, add the database rules your design allows, and generate the
migration with `makemigrations`. Read the generated migration before applying it.

*Hint:* think about what value the column gets for rows that already exist, and
whether the migration locks or rewrites the table. For this lab a simple default
is fine; state the trade-off in Limitations.

*Checkpoint 3:* `makemigrations --check --dry-run` is clean, `migrate` applies,
and a ticket created before the change reads back with an empty list (create it
first, then migrate, or create it through `psql` on a scratch database state you
control).

### Step 4: Validation and serialisation (20 min)

Expose the field and implement the normalisation and validation rules in the
serializer layer. Keep the existing "reject unknown keys" behavior working.

*Hint:* decide the order of operations: normalise first, then validate
characters and length, then collapse duplicates, then count. Criterion 7 and
criterion 6 interact; a test with six inputs that collapse to four should
tell you if you got the order right.

*Checkpoint 4:* use `curl` with the Bearer token against the running API to
create a ticket with `["  VIP ", "refund", "vip"]` and read it back.

### Step 5: Tests (20 min)

Write the tests next to the existing ones. Use a test per rule, and test the
boundaries (30 vs 31 characters, 5 vs 6 labels, leading and trailing hyphen,
empty array, wrong types). For criterion 10, write a test that bypasses the
serializer.

*Hint:* a good test fails for the right reason before the code exists.
Try one rule test-first and watch it fail.

*Checkpoint 5:* the full test suite passes, and each new test name states the
rule it covers.

### Step 6: Documentation and the full check (10 min)

Update `docs/api.md`. Then run, in Docker, and read each result: `manage.py
check`, `manage.py test`, `makemigrations --check --dry-run`, `ruff check .`,
`ruff format --check .`. If an existing test fails, find out why; do not edit
it to pass.

*Checkpoint 6:* every command exits 0. Exercise the endpoint once more with
`curl` to confirm what the tests claim.

## Constraints

- Docker only; never run Python, Node or `manage.py` on the host.
- No new dependencies and no changes to the lock files.
- Do not change the Compose files, CI, settings or the existing tests.
- Backend only; leave `frontend/` alone.

## Deliverables

- Code, migration, tests and the `docs/api.md` update on branch
  `challenge/<name>`.
- A pull request following the submission format in [`../README.md`](../README.md),
  including your storage-design notes and the self-assessment.

## Out of scope

Filtering, searching, sorting or counting by label; a label catalogue or
autocomplete endpoint; per-label permissions; label colours; a user interface;
renaming labels; status-transition rules; pagination; deleting tickets.
