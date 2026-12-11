# TriageDesk Lab

Independent practice lab: a ticket triage app with a SvelteKit frontend, a
Django backend and PostgreSQL. Docker is the only runtime: nothing is
installed on the host besides Docker and Docker Compose.

| Service    | Image / base          | Host address (localhost only) |
|------------|-----------------------|-------------------------------|
| `frontend` | `node:24-alpine`      | http://127.0.0.1:5173         |
| `backend`  | `python:3.12-slim`    | http://127.0.0.1:8000         |
| `db`       | `postgres:17-alpine`  | `127.0.0.1:5432`              |

> The frontend still runs a placeholder server until SvelteKit is scaffolded
> in TD-003.

## Requirements

- Docker Engine with the Compose v2 plugin (`docker compose`). The standalone
  `docker-compose` binary works the same way.

## Startup

```sh
cp .env.example .env            # then set POSTGRES_PASSWORD and DJANGO_SECRET_KEY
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
database** and the installed frontend dependencies. Use it only when you want
a clean slate.

## Development workflow

- **Hot reload**: `./backend` and `./frontend` are bind-mounted into `/app`, so
  host edits are visible in the containers immediately.
- **Named volumes**: `postgres_data` holds the database, `frontend_node_modules`
  holds `node_modules`. Both survive `stop`, `down` and image rebuilds.
- **Dependencies**: npm packages install inside the container on startup.
  Run tools through the containers, e.g.
  `docker compose exec frontend npm install <pkg>`. Python dependencies are
  described under *Backend*.
- **Restart policy**: every service uses `restart: unless-stopped`; a crashed
  process is restarted, but a service you stopped stays stopped.

## Backend

Django 5.2 LTS with Django REST Framework, in `backend/`:

- `config/`: project settings, URLs, WSGI/ASGI entry points.
- `health/`: `GET /api/health/` returns `{"status": "ok"}`. It is the
  container's liveness probe, so it is public and does not touch the database.

Common commands (all run in the container):

```sh
docker compose exec backend python manage.py check
docker compose exec backend python manage.py test
docker compose exec backend ruff check .
docker compose exec backend ruff format --check .
```

### Configuration

Settings come from environment variables (`.env`); see `.env.example`.

| Variable               | Default        | Notes                                     |
|------------------------|----------------|-------------------------------------------|
| `DJANGO_SECRET_KEY`    | none, required | Startup fails if it is missing             |
| `DJANGO_DEBUG`         | `false`        | Must be a boolean; invalid values fail     |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,backend` | Comma-separated             |
| `DJANGO_LOG_LEVEL`     | `INFO`         |                                           |

### Security defaults

- No fallback secret key, and `DEBUG` is off unless explicitly enabled.
- DRF denies by default (`IsAuthenticated`, no authentication classes yet);
  public endpoints such as the health check opt in explicitly.
- JSON-only renderers and parsers, so there's no browsable API.
- `nosniff`, `X-Frame-Options: DENY` and `Referrer-Policy: same-origin`
  headers; secure, HTTP-only cookies when `DEBUG` is off.
- Requests with a `Host` outside `DJANGO_ALLOWED_HOSTS` are rejected.
- The container runs as an unprivileged user (`app`, uid 1000).
- Dependencies are installed with `pip --require-hashes`.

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

## Known limitations

- **File events on macOS VMs.** Colima's default (`mountInotify: false`)
  and some other Docker Desktop alternatives do not forward inotify events
  across bind mounts. File changes do propagate, but event-based watchers may
  not see them. Django's `runserver` reloader polls, so it is unaffected; the
  Vite dev server in TD-003 should set `server.watch.usePolling: true`, or
  enable `mountInotify` in Colima.
- **Database port exposed to localhost** for local tooling (psql, GUI
  clients). Remove the `ports` entry from `db` if you don't need it.
- **Credentials** in `.env` are for local development only; `.env` is
  git-ignored.
- **No database configured yet.** `DATABASES` is empty until TD-004, so
  anything that touches the ORM fails. There is no SQLite fallback.
- **Development server.** The backend runs `runserver`; a production server
  (e.g. gunicorn) and HTTPS settings (`SECURE_HSTS_SECONDS`,
  `SECURE_SSL_REDIRECT`) are out of scope. `check --deploy` reports only those
  two warnings.
- **Dev tools in the image.** `ruff` is installed in the same image as the app.
- **Frontend placeholder** has no application logic until TD-003.
