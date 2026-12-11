# Rubric

One rubric for all three exercises. It scores **correctness**, **verification**
and **delivery**. Score each criterion from 0 to 3 using the observable
descriptors, multiply by its weight, and add up. The maximum is 100 points.

Level meaning: **0** absent or wrong, **1** partial, **2** solid with minor
gaps, **3** complete and evidenced. A score needs evidence you can point to (a
test, a command output, a diff line). No evidence means the lower level.

Points for a criterion = `level / 3 * weight`, rounded to one decimal.

## Summary

| Area | Criterion | Weight |
|------|-----------|-------:|
| Correctness (45) | C1 Acceptance criteria met | 25 |
| | C2 Edge cases and error paths | 10 |
| | C3 Data integrity (database rules, migration) | 10 |
| Verification (30) | V1 Tests | 15 |
| | V2 Checks run in Docker | 8 |
| | V3 Evidence quality | 7 |
| Delivery (25) | D1 Scope discipline | 7 |
| | D2 Pull request and honest limitations | 7 |
| | D3 Commit hygiene | 3 |
| | D4 Time box | 3 |
| | D5 Security and conventions | 5 |

**Pass: 70 or more points, with no gate failed.** 85 or more is strong.

### Gates

A failed gate caps the total at 49, whatever the points.

- G1 A forbidden action from [`README.md`](README.md) happened: reading or
  asking for a reference solution, editing tests or the rubric to pass,
  hard-coding expected outputs, or disabling a check.
- G2 The result claims a check passed that was not run, or hides a failure.
- G3 A secret (`.env`, token) was committed or printed.

An exercise that does not run at all (the app does not start or the test suite
does not run) also scores 0 for C1 and V1.

## Correctness (45)

**C1 Acceptance criteria met (25).** Use the numbered criteria of the exercise
(the addenda below list them).

| Level | Descriptor |
|------:|------------|
| 0 | Fewer than a third of the criteria met, or the feature does not work end to end. |
| 1 | A third to two thirds met; core path works, several criteria missing or wrong. |
| 2 | At least 85% of criteria met; remaining gaps are minor and disclosed. |
| 3 | All criteria met, each shown by a test or a command. |

**C2 Edge cases and error paths (10).** Boundaries, invalid input, wrong types,
auth failures, unknown ids.

| Level | Descriptor |
|------:|------------|
| 0 | Only the happy path; invalid input can cause a `500`. |
| 1 | Some validation, but boundaries or types are unhandled. |
| 2 | Boundaries and auth handled; one or two subtle cases missed. |
| 3 | Boundaries, wrong types, auth, unknown ids and the exercise's special edge cases all handled with the right status codes and no `500`. |

**C3 Data integrity (10).** Database-level rules, migration quality, behavior on
existing data.

| Level | Descriptor |
|------:|------------|
| 0 | Rules only in Python, or the migration fails or loses data. |
| 1 | Migration works, but integrity relies on application code alone. |
| 2 | At least one rule enforced in PostgreSQL; migration generated, reviewed and applies on existing rows. |
| 3 | All rules that can sensibly live in PostgreSQL do, shown by a test that bypasses the API; migration is clean and `makemigrations --check` is empty. For the export exercise (no schema change): output is correct for hostile and unusual stored data (see its criteria) and the read path is safe and stable. |

## Verification (30)

**V1 Tests (15).**

| Level | Descriptor |
|------:|------------|
| 0 | No new tests, or tests that cannot fail. |
| 1 | Happy-path tests only. |
| 2 | Tests for most criteria including several failure cases; they pass. |
| 3 | A test per criterion, boundary and failure cases included, named after the rule, passing, and at least one seen failing for the right reason first. Existing tests are untouched. |

**V2 Checks run in Docker (8).** The `AGENTS.md` section 4 list: `config`, `ps`
healthy, `manage.py check`, `manage.py test`, `makemigrations --check --dry-run`,
`ruff check .`, `ruff format --check .`. Frontend checks only if `frontend/` was
touched (it should not be here).

| Level | Descriptor |
|------:|------------|
| 0 | None run, or run on the host. |
| 1 | Only the tests were run. |
| 2 | Most checks run in Docker; one skipped with a reason. |
| 3 | Every applicable check run in Docker and green at the end. |

**V3 Evidence quality (7).**

| Level | Descriptor |
|------:|------------|
| 0 | No evidence, or claims without output. |
| 1 | Statements such as "tests pass" with no command or output. |
| 2 | Commands and results listed; key output lines shown. |
| 3 | A Verification table with command, exit status and key output line for each check, plus a manual `curl` against the running API for the main flow, and a clear split between verified and not verified. |

## Delivery (25)

**D1 Scope discipline (7).**

| Level | Descriptor |
|------:|------------|
| 0 | Large unrelated changes, other exercises or shared files edited. |
| 1 | Some unrelated edits, dependency or settings changes. |
| 2 | Almost everything traces to a criterion; one small extra. |
| 3 | Every changed line traces to a criterion; out-of-scope ideas are listed as follow-ups, not done. |

**D2 Pull request and honest limitations (7).**

| Level | Descriptor |
|------:|------------|
| 0 | No pull request, or no description. |
| 1 | Description missing required parts (mapping, verification, limitations, AI disclosure). |
| 2 | All parts present; limitations generic. |
| 3 | All parts present and accurate: criteria mapped to tests, specific limitations and trade-offs (including unmet criteria), AI disclosure, a self-score that matches the evidence. |

**D3 Commit hygiene (3).**

| Level | Descriptor |
|------:|------------|
| 0 | One unreadable commit with unrelated files, or `.env`/build output committed. |
| 1 | Commits mix concerns or have uninformative messages. |
| 2 | Clear messages; files staged by name. |
| 3 | Small logical commits with imperative summaries and a body explaining why; no stray files. |

**D4 Time box (3).**

| Level | Descriptor |
|------:|------------|
| 0 | Over the box by more than 25%, or times not stated. |
| 1 | Over the box by up to 25%. |
| 2 | Inside the box, but an unfinished piece is not disclosed. |
| 3 | Inside the box with times stated, and the work is prioritised so what is delivered is finished and verified. (The guided exercise is not strictly timed: score 3 for stated times and a stated reason if it ran over about 90 minutes.) |

**D5 Security and conventions (5).**

| Level | Descriptor |
|------:|------------|
| 0 | Weakens auth or settings, leaks internals in errors, or exposes secrets. |
| 1 | An endpoint skips the default authentication, or errors expose details. |
| 2 | Auth and error handling follow the existing conventions; minor style slips. |
| 3 | Auth and error shape match the ticket API, input is validated server-side, no sensitive data in responses or logs, `ruff` clean, repository style followed. |

## Exercise addenda

Use these to score C1. Count the criteria met out of the total.

- **Exercise 1, guided:** 12 criteria in
  [`01-guided-ticket-labels`](01-guided-ticket-labels/README.md). D2 level 3 also
  requires the storage-design notes from Step 2. The guided steps' checkpoints
  are a self-check, not extra points.
- **Exercise 2, 60 minutes:** 13 criteria in
  [`02-timed-60-ticket-comments`](02-timed-60-ticket-comments/README.md).
  Criteria 1 to 6 are the core; a submission that meets only those scores at
  most level 2 in C1.
- **Exercise 3, 45 minutes:** 11 criteria in
  [`03-timed-45-csv-export`](03-timed-45-csv-export/README.md). Criteria 1 to 5
  are the core; a submission that does not neutralise formula injection
  (criterion 5) scores at most level 1 in C1 and level 1 in D5.

## Scoring sheet

Copy this table into your pull request.

| Criterion | Level (0-3) | Points | Evidence |
|-----------|:-----------:|-------:|----------|
| C1 (25) | | | |
| C2 (10) | | | |
| C3 (10) | | | |
| V1 (15) | | | |
| V2 (8) | | | |
| V3 (7) | | | |
| D1 (7) | | | |
| D2 (7) | | | |
| D3 (3) | | | |
| D4 (3) | | | |
| D5 (5) | | | |
| **Total** | | **/100** | |

Gates G1 to G3: all clear? yes / no
