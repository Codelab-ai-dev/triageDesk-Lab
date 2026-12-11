# TriageDesk Lab

Independent practice lab: a ticket triage app with a SvelteKit frontend, a
Django backend and PostgreSQL. Docker is the only runtime: nothing is
installed on the host besides Docker and Docker Compose.

Contributing, human or AI: read [`AGENTS.md`](AGENTS.md) (also imported by
[`CLAUDE.md`](CLAUDE.md)) for the workflow, Docker-only rules and PR conventions.

| Service    | Image / base          | Host address (localhost only) |
|------------|-----------------------|-------------------------------|
| `frontend` | `node:24-alpine`      | http://127.0.0.1:5173         |
| `backend`  | `python:3.12-slim`    | http://127.0.0.1:8000         |
| `db`       | `postgres:17-alpine`  | `127.0.0.1:5432`              |

## Requirements

- Docker Engine with the Compose v2 plugin (`docker compose`). The standalone
  `docker-compose` binary works the same way.

## Startup

```sh
cp .env.example .env            # then set POSTGRES_PASSWORD, DJANGO_SECRET_KEY, DJANGO_API_TOKEN
docker compose config --quiet   # validate the configuration
docker compose up -d --build    # build images and start in the background
docker compose ps               # db and backend should report (healthy)
```

Startup order is enforced: `backend` starts only once the `db` health check
(`pg_isready`) passes, and `frontend` starts after `backend`.

Logs: `docker compose logs -f [service]`.

If a host port is taken, change `FRONTEND_PORT`, `BACKEND_PORT` or `DB_PORT`
in `.env`. Ports are always bound to `127.0.0.1`.

## Shutdown

```sh
docker compose stop    # stop containers, keep them and all data
docker compose down    # remove containers and network, keep named volumes
```

`docker compose down -v` also deletes the named volumes, which **erases the
database** and the installed frontend dependencies. Prefer
`scripts/reset-workspace.sh` (see *Assessment reset*) for a clean slate.

## Assessment reset

For timed practice you can return the workspace to a known clean state:

```sh
scripts/reset-workspace.sh                         # asks you to type the project name
scripts/reset-workspace.sh --yes-delete-all-data   # non-interactive (CI, scripts)
```

The script resolves the Compose project like Compose does
(`COMPOSE_PROJECT_NAME` in the environment, then in `.env`, then the `name:` in
`compose.yaml`), prints the containers, volumes and network it will delete, and
asks for confirmation. Any other answer, an empty answer, EOF, or no terminal
without the flag aborts with a non-zero exit code and deletes nothing. It works
with `docker compose` or the standalone `docker-compose`.

- **Deleted**: the containers, network and named volumes of that project only
  (`postgres_data`: the database; `frontend_node_modules`), via
  `down -v --remove-orphans`. No global prune, no pattern-based deletion.
- **Then**: it rebuilds and starts the stack, waits until every service is
  healthy and checks that all migrations are applied (empty database) and that
  `node_modules` is installed.
- **Preserved**: your working tree (including uncommitted edits), git
  branches, `.env`, built images, and every other Compose project.
- `stop`, `down` and restarts keep all data; only this reset (or a manual
  `down -v`) deletes it.

To also start the code from a known point, use
`scripts/start-challenge.sh <name> [ref]`. It creates and switches to branch
`challenge/<name>` from `ref` (default `main`). It refuses if the working tree
has uncommitted or untracked changes or if the branch already exists, and it
never resets, cleans or deletes anything.

## Development workflow

- **Hot reload**: `./backend` and `./frontend` are bind-mounted into `/app`, so
  host edits are visible in the containers immediately.
- **Named volumes**: `postgres_data` holds the database, `frontend_node_modules`
  holds `node_modules`. Both survive `stop`, `down` and image rebuilds.
- **Dependencies**: managed inside the containers; see *Backend* and
  *Frontend*.
- **Restart policy**: every service uses `restart: unless-stopped`; a crashed
  process is restarted, but a service you stopped stays stopped.

## Backend

Django 5.2 LTS with Django REST Framework, in `backend/`:

- `config/`: project settings, URLs, WSGI/ASGI entry points.
- `health/`: public probes.
  - `GET /api/health/` (liveness, used by the Compose health check) returns
    `{"status": "ok"}` without touching the database.
  - `GET /api/health/ready/` (readiness) runs `SELECT 1` against PostgreSQL
    and returns `503 {"status": "unavailable"}` if that fails. Error details
    are logged, never returned.

- `tickets/`: the ticket REST API under `/api/tickets/`, authenticated with a
  shared Bearer token (`DJANGO_API_TOKEN`). Contract, validation rules and
  limitations: [docs/api.md](docs/api.md).

On startup the container applies pending migrations (`migrate --noinput`)
before starting `runserver`; Compose only starts it once the database is
healthy.

Common commands (all run in the container):

```sh
docker compose exec backend python manage.py check
docker compose exec backend python manage.py test          # uses a throwaway test_<db> database
docker compose exec backend python manage.py makemigrations
docker compose exec backend python manage.py migrate
docker compose exec backend ruff check .
docker compose exec backend ruff format --check .
```

- `accounts/`: the custom user model, the shared-token authentication and a
  read-only `GET /api/users/` (active users, `id` and `username`) used to pick
  assignees. See [docs/api.md](docs/api.md).

### Creating users

There is no user UI. Create users (assignees) from the command line:

```sh
docker compose exec backend python manage.py createsuperuser
# or, for a regular user without a password:
docker compose exec backend python manage.py shell -c \
  "from accounts.models import User; User.objects.create_user(username='ana', password=None)"
```

Only active users appear in the assignee list; deactivating a user removes
them from it.

### User model

`accounts.User` (`AUTH_USER_MODEL`) extends Django's `AbstractUser` without
changes for now, so fields can be added later without swapping the user
model on a live database.

> Upgrading an existing dev database from before TD-005: it was migrated with
> `auth.User`, so it must be recreated once (it holds no app data yet):
> `docker compose stop backend`, then
> `docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d postgres -c "DROP DATABASE \"$POSTGRES_DB\";" -c "CREATE DATABASE \"$POSTGRES_DB\" OWNER \"$POSTGRES_USER\";"'`,
> then `docker compose up -d backend`.

### Ticket model

`tickets.Ticket` (`backend/tickets/models.py`):

| Field         | Type                         | Rules                                             |
|---------------|------------------------------|---------------------------------------------------|
| `title`       | varchar(200)                 | Required, must contain a non-whitespace character |
| `description` | text                         | Optional, defaults to `""`                        |
| `priority`    | `low`, `medium`, `high`, `critical` | Defaults to `medium`                       |
| `status`      | `open`, `in_progress`, `resolved`, `closed` | Defaults to `open`                 |
| `assignee`    | FK to `accounts.User`, nullable | Deleting the user unassigns the ticket (`SET_NULL`) |
| `created_at`  | timestamptz                  | Set on insert                                     |
| `updated_at`  | timestamptz                  | Set on every save, never earlier than `created_at` |

- Value rules are PostgreSQL `CHECK` constraints, so they hold even for
  writes that bypass Django. `full_clean()` reports the same rules as
  validation errors.
- Default ordering is newest first, with `id` as tie-breaker so pages are
  stable. Indexes cover `status`, `priority`, `assignee` and that ordering.
- Workflow rules (allowed status transitions, assignment rules) are not part
  of the model; they come with TD-009.

### Configuration

Settings come from environment variables (`.env`); see `.env.example`.

| Variable               | Default        | Notes                                     |
|------------------------|----------------|-------------------------------------------|
| `DJANGO_SECRET_KEY`    | none, required | Startup fails if it is missing             |
| `DJANGO_API_TOKEN`     | none, required | Bearer token for `/api/tickets/`; startup fails if it is missing or shorter than 32 characters |
| `DJANGO_DEBUG`         | `false`        | Must be a boolean; invalid values fail     |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,backend` | Comma-separated             |
| `DJANGO_LOG_LEVEL`     | `INFO`         |                                           |
| `POSTGRES_HOST`, `POSTGRES_PORT` | `db`, `5432` (set in Compose) | Docker DNS name of the database |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | from `.env` | Password required |
| `DJANGO_DB_CONN_MAX_AGE` | `60`         | Seconds to keep connections open           |
| `POSTGRES_SSLMODE`     | `prefer`       | libpq `sslmode`                            |

The database is PostgreSQL only: every `POSTGRES_*` connection variable is
required and Django refuses to start without it. There is no SQLite fallback.

### Security defaults

- No fallback secret key, and `DEBUG` is off unless explicitly enabled.
- DRF denies by default (`IsAuthenticated` with Bearer-token authentication);
  public endpoints such as the health check opt in explicitly.
- JSON-only renderers and parsers, so there's no browsable API.
- `nosniff`, `X-Frame-Options: DENY` and `Referrer-Policy: same-origin`
  headers; secure, HTTP-only cookies when `DEBUG` is off.
- Requests with a `Host` outside `DJANGO_ALLOWED_HOSTS` are rejected.
- The container runs as an unprivileged user (`app`, uid 1000).
- Dependencies are installed with `pip --require-hashes`.
- Secrets reach the container only as runtime environment variables. They
  are not in the image or in git, and `.env` is excluded from the build
  context.

### Updating Python dependencies

Direct dependencies live in `requirements.in` (runtime) and
`requirements-dev.in` (tools). The `.txt` files are hash-pinned locks
generated with pip-tools in a throwaway container:

```sh
docker run --rm -v "$PWD/backend:/w" -w /w python:3.12-slim sh -c \
  "pip install -q pip-tools \
   && pip-compile --strip-extras --generate-hashes --allow-unsafe -o requirements.txt requirements.in \
   && pip-compile --strip-extras --generate-hashes -o requirements-dev.txt requirements-dev.in"
docker compose build backend
```

## Frontend

SvelteKit with Svelte 5 (runes) and TypeScript in strict mode, in
`frontend/`. The Vite dev server listens on port 5173 with hot module
replacement. Common commands (all run in the container):

```sh
docker compose exec frontend npm run check    # svelte-check type check
docker compose exec frontend npm run lint     # Prettier + ESLint
docker compose exec frontend npm run format   # apply Prettier
docker compose exec frontend npm run build    # production build (adapter-node)
docker compose exec frontend npm audit
```

### Ticket dashboard

Pages: `/` (ticket list), `/tickets/new` (create) and `/tickets/<id>` (view and
edit). Forms are SvelteKit form actions: they work without JavaScript and
`use:enhance` adds the pending state and in-place validation messages.

- **The browser never talks to Django and never sees the token.** Server code
  (`+page.server.ts` load functions and actions) calls `BACKEND_URL`
  (`http://backend:8000`) with `DJANGO_API_TOKEN`. The client lives in
  `src/lib/server/api.ts`; SvelteKit refuses to bundle anything under
  `lib/server` or `$app/env/private` into browser code. Both variables are
  declared in `src/env.ts` (this SvelteKit 3 release replaces
  `$env/dynamic/private` with `defineEnvVars` and `$app/env/private`) and
  `DJANGO_API_TOKEN` is required by `compose.yaml`.
- Backend calls time out after 5 s. A network failure, timeout, 5xx or 401
  shows a generic "service not available" page with a retry link; response
  bodies and the token are never forwarded or logged. Only 400 validation
  messages for known fields are shown, next to their field (`non_field_errors`
  and similar appear in a summary at the top of the form).
- Updates send a PATCH with only the fields that changed. Business rules
  (status transitions, assignment) belong to the API (TD-009); the UI only
  shows what it returns.
- Ticket ids in URLs must be positive integers (`src/params`), otherwise 404.

### Dependencies

- Versions are exact (`save-exact=true`) and locked in `package-lock.json`.
- On startup the container runs `npm ci` into the `frontend_node_modules`
  volume, but only when `package-lock.json` has changed since the last
  install.
- Add a package with `docker compose exec frontend npm install -D <pkg>`.
  `node_modules` never exists on the host.

### Security defaults

- Content Security Policy from SvelteKit (`csp` in `vite.config.ts`): no
  inline scripts except SvelteKit's own, which get a nonce; no plugins
  (`object-src 'none'`), no framing.
- `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin`, COOP
  and a restrictive `Permissions-Policy`, set in `src/hooks.server.ts`.
- npm never runs dependency install scripts (`ignore-scripts=true`).
- The container runs as the unprivileged `node` user.
- `robots.txt` disallows crawling (internal tool).

> Upgrading from TD-001: the old `frontend_node_modules` volume is owned by
> root. Recreate it once with `docker compose rm -sf frontend` and then
> `docker volume rm triagedesk_frontend_node_modules`.

## Continuous integration

`.github/workflows/ci.yml` (workflow `CI`, job `compose`) runs on every pull
request and on pushes to `main`. It uses only Docker Compose, like local
development, and runs these steps in order; any failure fails the job:

1. `scripts/ci-env.sh` builds `.env` from `.env.example`, replacing every
   `*_PASSWORD`, `*_SECRET_KEY` and `*_TOKEN` with a random value (masked in
   the log).
2. `docker compose config --quiet`, `docker compose build`, then
   `docker compose up -d --wait db backend`.
3. Backend: `manage.py check`, `makemigrations --check --dry-run`,
   `manage.py test`, `ruff check .`, `ruff format --check .`.
4. Frontend (`run --rm --no-deps`): `npm run check`, `npm run lint`,
   `npm run build`.
5. On failure the Compose logs are printed; the stack is always removed
   (`down -v`).

Reproduce locally with the same commands, using a scratch checkout or a
project name so your own stack is untouched:

```sh
./scripts/ci-env.sh                     # refuses to overwrite an existing .env
docker compose -p ci up -d --build --wait db backend
docker compose -p ci exec -T backend python manage.py test
docker compose -p ci run --rm --no-deps frontend npm run check
docker compose -p ci down -v
```

A failing run only *blocks a merge* if the `CI` check is required: a repository
admin should enable branch protection on `main` and require the status check
`Compose, backend and frontend`. This is a repository setting and is not
configured by the workflow.

## Known limitations

- **Assessment reset scope.** It resets Docker data only. The code is your
  responsibility: use `scripts/start-challenge.sh` or git. The reset
  takes an image build plus a first start (database initialisation, migrations
  and `npm ci` into the empty volume), roughly 15 to 20 seconds with cached
  images and a warm network; it needs network access for `npm ci`. Anyone who can run Docker can run the reset: the confirmation
  guards against mistakes, not against intent. The flag name is deliberate;
  do not put it in shared aliases.

- **File events on macOS VMs.** Colima's default (`mountInotify: false`)
  and some other Docker Desktop alternatives do not forward inotify events
  across bind mounts. File changes do propagate, but event-based watchers may
  not see them. Django's `runserver` reloader polls, and Vite is configured
  with `server.watch.usePolling`, so both reload correctly at a small CPU
  cost.
- **Database port exposed to localhost** for local tooling (psql, GUI
  clients). Remove the `ports` entry from `db` if you don't need it.
- **Credentials** in `.env` are for local development only; `.env` is
  git-ignored.
- **Changing `POSTGRES_PASSWORD` later.** PostgreSQL applies it only when
  the `postgres_data` volume is first created. To change it afterwards,
  update the role too:
  `docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "ALTER ROLE \"$POSTGRES_USER\" PASSWORD '"'"'$POSTGRES_PASSWORD'"'"';"'`
  (run it after restarting `db` with the new `.env`).
- **Superuser database role.** The app connects with the role created by the
  postgres image, which is a superuser (also needed to create the test
  database). A least-privilege app role is a production concern.
- **Automatic migrations on startup** suit a single-instance dev setup; with
  several replicas they should run as a separate one-off step.
- **Development server.** The backend runs `runserver`; a production server
  (e.g. gunicorn) and HTTPS settings (`SECURE_HSTS_SECONDS`,
  `SECURE_SSL_REDIRECT`) are out of scope. `check --deploy` reports only those
  two warnings.
- **Dev tools in the image.** `ruff` is installed in the same image as the app.
- **Frontend host port.** Vite's HMR client assumes the page is served on
  port 5173. If you change `FRONTEND_PORT`, set `server.hmr.clientPort` too.
- **`style-src 'unsafe-inline'`** is allowed because Svelte transitions and
  inline style attributes need it. Scripts stay strict.
- **Dashboard scope.** No pagination, filtering or sorting (TD-008), no delete,
  no authentication of people (the whole UI shares one API token), no
  optimistic-concurrency check (last write wins), light theme only. Timestamps
  are shown in UTC. The list loads every ticket.
- **Dashboard checks.** Verified over HTTP and by code review; no automated
  browser or screen-reader testing has been run yet, and there are no
  frontend unit tests.
- **Frontend runs the dev server.** A production image (`node build`) is out
  of scope; the build is only verified.
- **CI scope and cost.** CI builds the images from scratch on each run (no
  layer cache) and installs frontend dependencies with `npm ci`, so runs take a
  few minutes. It does not run `npm audit`, deploy anything or test the
  frontend dev server. The checkout is made world-writable inside the runner
  so the unprivileged container users can write caches.
