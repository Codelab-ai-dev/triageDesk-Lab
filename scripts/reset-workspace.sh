#!/usr/bin/env bash
# Resets the Docker data of THIS Compose project to a fresh state: deletes its
# containers, network and named volumes (database, node_modules), then rebuilds
# and starts everything. Nothing outside the resolved project is touched.
#
# Usage:
#   scripts/reset-workspace.sh                       interactive confirmation
#   scripts/reset-workspace.sh --yes-delete-all-data non-interactive
set -euo pipefail

CONFIRM_FLAG="--yes-delete-all-data"
WAIT_TIMEOUT="${RESET_WAIT_TIMEOUT:-300}"

usage() {
	cat <<USAGE
Usage: scripts/reset-workspace.sh [$CONFIRM_FLAG]

Deletes the containers, network and named volumes of this Compose project
(database and node_modules included), then rebuilds and starts it fresh.
Without $CONFIRM_FLAG you must type the project name to confirm; without a
terminal the flag is mandatory. Anything else aborts and deletes nothing.
USAGE
}

die() {
	echo "error: $*" >&2
	exit 1
}

confirmed_by_flag=false
for arg in "$@"; do
	case "$arg" in
	"$CONFIRM_FLAG") confirmed_by_flag=true ;;
	-h | --help)
		usage
		exit 0
		;;
	*)
		usage >&2
		die "unknown argument: $arg"
		;;
	esac
done

cd "$(dirname "${BASH_SOURCE[0]}")/.."
[ -f compose.yaml ] || die "compose.yaml not found in $PWD"

# docker compose (plugin) or docker-compose (standalone).
if docker compose version >/dev/null 2>&1; then
	compose=(docker compose)
elif command -v docker-compose >/dev/null 2>&1; then
	compose=(docker-compose)
else
	die "neither 'docker compose' nor 'docker-compose' is available"
fi

# Resolve the project name the way Compose does: COMPOSE_PROJECT_NAME from the
# environment, then from .env, then the top-level `name:` of compose.yaml.
resolve_project() {
	local name="${COMPOSE_PROJECT_NAME:-}"
	if [ -z "$name" ] && [ -f .env ]; then
		name=$(sed -n 's/^[[:space:]]*COMPOSE_PROJECT_NAME[[:space:]]*=[[:space:]]*//p' .env | tail -n 1 | sed -e 's/[[:space:]]*#.*$//' -e 's/^"\(.*\)"$/\1/' -e "s/^'\(.*\)'\$/\1/")
	fi
	if [ -z "$name" ]; then
		name=$(sed -n 's/^name:[[:space:]]*//p' compose.yaml | head -n 1 | sed -e 's/[[:space:]]*#.*$//' -e 's/^"\(.*\)"$/\1/' -e "s/^'\(.*\)'\$/\1/")
	fi
	printf '%s' "$name"
}

project=$(resolve_project)
[[ "$project" =~ ^[a-z0-9][a-z0-9_-]*$ ]] ||
	die "cannot resolve a valid Compose project name (got '$project')"

# Always pass -p so the plan shown and the commands run use the same project.
compose+=(-p "$project")
label="com.docker.compose.project=$project"

containers=$(docker ps -a --filter "label=$label" --format '{{.Names}} ({{.Status}})')
volumes=$(docker volume ls --filter "label=$label" --format '{{.Name}}')
networks=$(docker network ls --filter "label=$label" --format '{{.Name}}')

indent() {
	local line
	if [ -z "$1" ]; then
		echo "    (none)"
		return
	fi
	while IFS= read -r line; do
		echo "    $line"
	done <<<"$1"
}

echo "Compose project: $project"
echo "This will DELETE the following Docker data (and nothing else):"
echo "  Containers:"
indent "$containers"
echo "  Volumes (all data inside is lost):"
indent "$volumes"
echo "  Networks:"
indent "$networks"
echo "Then the project is rebuilt and started fresh."
echo "Files in the working tree and git branches are NOT touched."

if [ "$confirmed_by_flag" = true ]; then
	echo "Confirmed with $CONFIRM_FLAG."
elif [ -t 0 ]; then
	printf 'Type the project name (%s) to confirm: ' "$project"
	answer=""
	read -r answer || true
	if [ "$answer" != "$project" ]; then
		echo "Confirmation did not match. Aborted; nothing was deleted." >&2
		exit 1
	fi
else
	echo "No terminal for confirmation: pass $CONFIRM_FLAG to proceed. Aborted; nothing was deleted." >&2
	exit 1
fi

echo "==> Deleting project '$project' (down -v --remove-orphans)"
"${compose[@]}" down -v --remove-orphans

echo "==> Rebuilding and starting"
up_help=$("${compose[@]}" up --help 2>&1 || true)
if [[ "$up_help" == *--wait* ]]; then
	"${compose[@]}" up -d --build --wait
else
	"${compose[@]}" up -d --build
	echo "Compose has no --wait; polling health for up to ${WAIT_TIMEOUT}s"
	deadline=$((SECONDS + WAIT_TIMEOUT))
	while :; do
		pending=0
		for service in $("${compose[@]}" config --services); do
			cid=$("${compose[@]}" ps -q "$service")
			state=$([ -n "$cid" ] && docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' "$cid" || echo missing)
			case "$state" in healthy | running) ;; *) pending=1 ;; esac
		done
		[ "$pending" -eq 0 ] && break
		[ "$SECONDS" -lt "$deadline" ] || die "services not healthy after ${WAIT_TIMEOUT}s"
		sleep 3
	done
fi

echo "==> Verifying fresh state"
"${compose[@]}" ps
"${compose[@]}" exec -T backend python manage.py migrate --check ||
	die "migrations are not fully applied"
"${compose[@]}" exec -T frontend test -f node_modules/.package-lock.sha256 ||
	die "node_modules was not installed from package-lock.json"
echo "Workspace '$project' reset: services healthy, migrations applied, dependencies installed."
