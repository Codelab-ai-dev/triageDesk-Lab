#!/bin/sh
# Installs dependencies into the node_modules volume with `npm ci` whenever
# package-lock.json changes, then runs the given command.
set -eu

stamp=node_modules/.package-lock.sha256
lock_hash=$(sha256sum package-lock.json | cut -d ' ' -f 1)

if [ ! -f "$stamp" ] || [ "$(cat "$stamp")" != "$lock_hash" ]; then
	echo "package-lock.json changed: running npm ci"
	npm ci --no-audit
	echo "$lock_hash" > "$stamp"
fi

exec "$@"
