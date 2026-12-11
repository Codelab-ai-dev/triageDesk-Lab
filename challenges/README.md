# Practice challenges

Three independent, fictional engineering exercises on the TriageDesk Lab code
base. This is a practice lab, **not a real assessment**: every company, person
and scenario below is invented, and nothing here is graded by a third party.

| # | Folder | Format | Time box |
|---|--------|--------|----------|
| 1 | [`01-guided-ticket-labels`](01-guided-ticket-labels/README.md) | Guided, step by step, with checkpoints and hints | About 90 minutes, not strictly timed |
| 2 | [`02-timed-60-ticket-comments`](02-timed-60-ticket-comments/README.md) | Timed, backend feature | 60 minutes |
| 3 | [`03-timed-45-csv-export`](03-timed-45-csv-export/README.md) | Timed, small and sharply scoped | 45 minutes |

All three are scored with the same [`RUBRIC.md`](RUBRIC.md): correctness,
verification and delivery.

## Why this lives in `challenges/`

The folder sits at the top level, next to `backend/` and `frontend/`, because
it is neither application code nor reference documentation: it is exercise
material. Keeping it out of `docs/` makes it easy to guard (see
[Starter guard](#starter-guard)) and impossible to confuse with the API docs.

## The starter is `main`

There is no separate starter project. The starter of every exercise is the
repository at `main`. The exercise folders contain only requirements,
acceptance criteria and the rubric. The timed exercises contain no hints, no
code and no code-like snippets. No solution exists in the repository, in a
branch or in a pull request, and none will be added.

## Independence

Each exercise can be done on its own, from `main`, in any order. They do not
depend on each other or on roadmap tickets that are still open (dashboard,
search/filter/pagination, status-transition rules, test suite). If one of those
lands first, the exercises stay valid: they do not touch that behavior. If you
believe an exercise conflicts with the code you see, report it instead of
guessing (see Rules).

## How to start

You need Docker and Docker Compose only (see the main [README](../README.md)
and [`AGENTS.md`](../AGENTS.md) section 3). Nothing runs on the host.

```sh
cp .env.example .env                 # first time only; set the three secrets
scripts/start-challenge.sh <name>    # creates and switches to branch challenge/<name> from main
scripts/reset-workspace.sh           # fresh database and dependencies for this Compose project
```

- Pick a name such as `labels`, `comments` or `csv`; the branch is
  `challenge/<name>`. The script refuses a dirty working tree and an existing
  branch, and never resets or deletes anything.
- `scripts/reset-workspace.sh` prints exactly which containers, volumes and
  network of your Compose project it will delete and asks you to type the
  project name. It touches no other project. If you share a machine, use your
  own Compose project name and ports (`AGENTS.md` section 3) and read the
  printed plan before you confirm. It needs network access the first time
  (`npm ci`).
- Start the clock when the reset finishes and `docker compose ps` shows `db`
  and `backend` healthy. Reading the exercise before you start is free; the
  timer covers everything after that, including the pull request.

## Timing rules

- The time box in each exercise is a hard stop, not a target. Stop when it
  runs out and deliver what you have, honestly described.
- Prefer a smaller, verified, delivered result to a larger unfinished one. The
  rubric rewards that.
- Write down your start and stop times (for example in the pull request).
- Do not extend the box and then report the original time.

## Rules

These follow `AGENTS.md` section 8; the repository rules still apply in full.

Allowed:

- Use the code, `README.md`, `docs/api.md`, Django, DRF and PostgreSQL
  documentation, and ordinary web search.
- Use an AI assistant, **if you disclose it** (below).
- Write your own tests, migrations and documentation updates.
- Run any command from the `AGENTS.md` command table through Docker.

Forbidden:

- Looking for, reading, requesting or reconstructing a reference solution,
  including in git history, other branches, forks, other directories or
  another person's pull request.
- Editing `RUBRIC.md` or an exercise's requirements, or editing or deleting
  existing tests, to make something pass. If an existing test or requirement
  seems wrong, say so in your pull request.
- Hard-coding expected outputs, special-casing test data, or disabling checks,
  linters or security settings.
- Work outside the exercise's scope, including other exercises, shared
  infrastructure and unrelated refactors. Record ideas as follow-ups instead.
- Adding dependencies, unless the exercise says so.
- Running destructive commands outside your own Compose project
  (`AGENTS.md` section 9).

If a rule is unclear or two rules conflict, stop and ask. Do not assume the
permissive reading.

## Disclosing AI assistance

Say in the pull request whether you used an AI assistant. If you did: which
tool, what it did (for example "wrote the first draft of the tests"), and what
you checked yourself. Not disclosing is a rubric penalty; using AI is not.

## How to submit

1. Commit on `challenge/<name>` following `AGENTS.md` section 6 (`TD-014:`
   is not required; use a clear prefix such as `challenge:`). Stage files by
   name. Never commit `.env`.
2. Push the branch and open a pull request against `main` of your own fork or
   copy. Do not merge it.
3. The pull request description contains, in this order:
   - start time, stop time and whether you stayed inside the time box;
   - AI assistance disclosure;
   - **Summary** of what you built;
   - mapping of each acceptance criterion (by number) to the change and the
     test that covers it, or "not done" with the reason;
   - a **Verification** table: command, exit status, key output line (for
     example `Ran 46 tests ... OK`, `All checks passed!`);
   - **Limitations**: what is missing, assumptions, risks and follow-ups.
4. Run the checks the exercise lists, in Docker, and paste the real results.
   Never claim a result you did not run.

## Self-assessment

1. Before you stop, re-read the acceptance criteria one by one and try each one
   against the running API (`curl`) and in a test.
2. Score yourself with [`RUBRIC.md`](RUBRIC.md): a level from 0 to 3 for each
   criterion, using the observable descriptors. Be conservative; if you cannot
   point to evidence, the level is lower.
3. Put the total and any criterion you scored 0 or 1 in your pull request,
   with one sentence on what you would do with more time.

## Starter guard

`scripts/check-challenges.sh` keeps the starter clean. It needs only `bash`,
`find` and `grep`, and CI runs it on every pull request. It fails when:

- a file in `challenges/` is not Markdown (so no `.py`, `.ts`, `.svelte`,
  `.js`, `.sql`, patches or data files), or an exercise folder holds anything
  but its `README.md`;
- a file name looks like solution material (`solution`, `answer`, `reference`,
  `spoiler`, `solved`, `patch`, `diff`);
- a Markdown file contains a code fence whose language is a programming
  language (`python`, `ts`, `js`, `svelte`, `sql`, `html`, `diff`, ...);
- an exercise README contains the words "solution", "answer key", "spoiler",
  "walkthrough" or "reference implementation", or lines that look like
  implementation code (for example Python or Django statements);
- a timed exercise README contains a fence other than plain `sh` or `text`, or
  the word "hint";
- a required file or section is missing.

The wording check does not apply to this file or to `RUBRIC.md`, which
legitimately talk about solutions, because it reads exercise READMEs only.
Run it with `scripts/check-challenges.sh` (exit status 0 means clean). It is a
tripwire against accidents, not a security boundary: it cannot recognise every
possible way of describing an implementation in prose.

## Limitations of these exercises

- Scoring is done by you or a reviewer; there is no automatic grader and no
  hidden tests. The acceptance criteria are written to be checked by hand and
  with tests that you write.
- The starter is `main`, so an exercise can drift if `main` changes. The
  criteria are written against the API as documented in `docs/api.md`.
- The guided exercise is not timed and cannot measure speed.
- Nothing prevents you from looking up a solution; the rules rely on honesty.
