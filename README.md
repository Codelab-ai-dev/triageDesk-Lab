# TriageDesk Lab

Independent practice lab: a ticket triage app with a SvelteKit frontend, a
Django backend and PostgreSQL. Docker is the only runtime: nothing is
installed on the host besides Docker and Docker Compose.

| Service    | Image / base          | Host address (localhost only) |
|------------|-----------------------|-------------------------------|
| `frontend` | `node:24-alpine`      | http://127.0.0.1:5173         |
| `backend`  | `python:3.12-slim`    | http://127.0.0.1:8000         |
| `db`       | `postgres:17-alpine`  | `127.0.0.1:5432`              |

> The backend and frontend currently run placeholder servers. Django is
> scaffolded in TD-002 and SvelteKit in TD-003.

## Requirements

- Docker Engine with the Compose v2 plugin (`docker compose`). The standalone
  `docker-compose` binary works the same way.

## Startup

```sh
cp .env.example .env            # then set POSTGRES_PASSWORD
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
- **Dependencies**: Python packages are pinned in `backend/requirements.txt`
  and installed into the image (rebuild with `docker compose build backend`
  after changing it). npm packages install inside the container on startup.
  Run tools through the containers, e.g.
  `docker compose exec frontend npm install <pkg>`.
- **Restart policy**: every service uses `restart: unless-stopped`; a crashed
  process is restarted, but a service you stopped stays stopped.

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
- **Placeholder servers** have no application logic. Their only purpose is to
  verify ports, health checks and bind mounts until TD-002 and TD-003 land.
