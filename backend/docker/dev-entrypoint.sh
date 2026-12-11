#!/bin/sh
# Applies pending migrations, then runs the given command. Compose only starts
# the backend once the database health check passes.
set -eu

python manage.py migrate --noinput

exec "$@"
