#!/bin/sh
# Writes .env from .env.example with every secret-looking key (*_PASSWORD,
# *_SECRET_KEY, *_TOKEN) replaced by a fresh random value. Used by CI; also
# handy to get a throwaway local environment. Refuses to overwrite a .env.
set -eu

[ -f .env.example ] || { echo "run from the repository root" >&2; exit 1; }
[ ! -e .env ] || { echo ".env already exists; not overwriting" >&2; exit 1; }

: > .env
while IFS= read -r line; do
	key=${line%%=*}
	case "$line" in
	'' | '#'* | [!A-Za-z_]*) printf '%s\n' "$line" >> .env ;;
	*=*)
		case "$key" in
		*_PASSWORD | *_SECRET_KEY | *_TOKEN)
			value=$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n')
			# Keep the value out of the Actions log.
			[ -z "${GITHUB_ACTIONS:-}" ] || echo "::add-mask::$value"
			printf '%s=%s\n' "$key" "$value" >> .env
			;;
		*) printf '%s\n' "$line" >> .env ;;
		esac
		;;
	*) printf '%s\n' "$line" >> .env ;;
	esac
done < .env.example
echo "wrote .env ($(grep -c '' .env) lines, secrets randomised)"
