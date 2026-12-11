#!/usr/bin/env bash
# Starts a challenge from a known git ref by creating branch challenge/<name>.
# Refuses on a dirty working tree and never resets, cleans or deletes anything.
#
# Usage: scripts/start-challenge.sh <name> [ref]   (ref defaults to main)
set -euo pipefail

die() {
	echo "error: $*" >&2
	exit 1
}

[ $# -ge 1 ] && [ $# -le 2 ] || die "usage: scripts/start-challenge.sh <name> [ref]"
name=$1
ref=${2:-main}

cd "$(dirname "${BASH_SOURCE[0]}")/.."

[[ "$name" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] ||
	die "invalid challenge name '$name' (letters, digits, '.', '_', '-')"
branch="challenge/$name"
git check-ref-format --branch "$branch" >/dev/null 2>&1 || die "invalid branch name '$branch'"

git rev-parse --verify --quiet "$ref^{commit}" >/dev/null || die "unknown ref '$ref'"

if [ -n "$(git status --porcelain --untracked-files=normal)" ]; then
	git status --short >&2
	die "working tree is not clean; commit or stash your changes first"
fi

if git show-ref --verify --quiet "refs/heads/$branch"; then
	die "branch '$branch' already exists; choose another name (existing branches are never overwritten)"
fi

git switch -c "$branch" "$ref"
echo "On branch $branch at $(git rev-parse --short HEAD) (from $ref)."
echo "Next: scripts/reset-workspace.sh for a fresh database and dependencies."
