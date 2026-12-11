#!/usr/bin/env bash
# Guards the "no solution in the starter" rule for challenges/.
#
# The starter of every exercise is the repository at main, so the challenges/
# folder may only hold requirements and rubric text. This script fails if it
# finds code, solution-like file names, code fences in a programming language,
# solution-revealing wording or code-like lines in an exercise README, hints
# in a timed exercise, or a missing required file or section.
#
# Needs only bash, find and grep. Run from anywhere:
#   scripts/check-challenges.sh
#
# The wording checks read exercise READMEs only (challenges/<exercise>/), so
# challenges/README.md and challenges/RUBRIC.md may talk about "solutions" in
# their rules without tripping the guard. It is a tripwire against accidents,
# not a security boundary.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
root=challenges
failures=0

fail() {
	echo "FAIL: $*" >&2
	failures=$((failures + 1))
}

[ -d "$root" ] || {
	echo "FAIL: $root/ does not exist" >&2
	exit 1
}

# 1. Required top-level files.
for f in README.md RUBRIC.md; do
	[ -f "$root/$f" ] || fail "missing $root/$f"
done

# 2. Only Markdown files exist: no code, patches, data or binaries.
while IFS= read -r path; do
	case "$path" in
	*.md) ;;
	*) fail "$path: only .md files are allowed in $root/ (no code, patches or data)" ;;
	esac
done < <(find "$root" -type f | sort)

# 3. No symlinks (they could point at code outside the folder).
while IFS= read -r path; do
	fail "$path: symbolic links are not allowed in $root/"
done < <(find "$root" -type l | sort)

# 4. File names must not look like solution material.
while IFS= read -r path; do
	if [[ "$(basename "$path")" =~ [Ss][Oo][Ll][Uu]|[Aa][Nn][Ss][Ww][Ee][Rr]|[Rr][Ee][Ff][Ee][Rr][Ee][Nn][Cc][Ee]|[Ss][Pp][Oo][Ii][Ll]|[Ss][Oo][Ll][Vv][Ee][Dd]|[Pp][Aa][Tt][Cc][Hh]|[Dd][Ii][Ff][Ff] ]]; then
		fail "$path: file name looks like solution material"
	fi
done < <(find "$root" -mindepth 1 | sort)

# 5. Exercise folders: exactly one README.md each, nothing else.
exercises=()
while IFS= read -r dir; do
	exercises+=("$dir")
done < <(find "$root" -mindepth 1 -maxdepth 1 -type d | sort)

[ "${#exercises[@]}" -ge 3 ] || fail "expected at least 3 exercise folders in $root/, found ${#exercises[@]}"

for dir in "${exercises[@]}"; do
	[ -f "$dir/README.md" ] || fail "$dir: missing README.md"
	extra=$(find "$dir" -mindepth 1 ! -path "$dir/README.md" | head -n 1)
	[ -z "$extra" ] || fail "$extra: an exercise folder may contain only README.md"
done

# 6. Code fences in any Markdown file: only plain, sh and text blocks.
while IFS= read -r file; do
	while IFS= read -r hit; do
		info=${hit#*:}
		info=${info#"${info%%[!\`[:space:]]*}"}
		info=${info%%[[:space:]]*}
		case "$info" in
		"" | sh | text) ;;
		*) fail "$file: code fence with language '$info' (only sh and text blocks are allowed): ${hit%%:*}" ;;
		esac
	done < <(grep -n '^[[:space:]]*```' "$file" || true)
done < <(find "$root" -type f -name '*.md' | sort)

# 7. Exercise README checks.
for dir in "${exercises[@]}"; do
	file="$dir/README.md"
	[ -f "$file" ] || continue

	# Required structure.
	for heading in "## Fictional context" "## Requirements" "## Acceptance criteria" \
		"## Constraints" "## Deliverables" "## Out of scope"; do
		grep -q -F -x -- "$heading" "$file" || fail "$file: missing section '$heading'"
	done
	grep -q -E '^1\. ' "$file" || fail "$file: no numbered acceptance criteria"
	grep -q -E '^\*\*Format:\*\*' "$file" || fail "$file: missing '**Format:**' line with the time box"

	# Solution-revealing wording (case-insensitive).
	if hit=$(grep -n -i -E 'solutions?|answer[ -]key|spoilers?|walkthrough|reference implementation|solved' "$file"); then
		fail "$file: solution-revealing wording: $(echo "$hit" | head -n 1)"
	fi

	# Lines that look like implementation code.
	if hit=$(grep -n -E '^[[:space:]]*(def |class [A-Za-z_]+[(:]|import |from [A-Za-z_.]+ import |const |let |function |@[a-z_.]+\(?)|(models|serializers|migrations|viewsets|permissions)\.[A-Za-z]+\(|=>|CREATE (TABLE|INDEX)|ALTER TABLE|SELECT .* FROM' "$file"); then
		fail "$file: line looks like implementation code: $(echo "$hit" | head -n 1)"
	fi

	# Timed exercises get no hints at all.
	case "$(basename "$dir")" in
	*timed*)
		if hit=$(grep -n -i -E '\bhints?\b' "$file"); then
			fail "$file: timed exercises must not contain hints: $(echo "$hit" | head -n 1)"
		fi
		;;
	esac
done

if [ "$failures" -gt 0 ]; then
	echo "check-challenges: $failures problem(s) found." >&2
	exit 1
fi
echo "check-challenges: OK (${#exercises[@]} exercises, no code, solutions or hints in timed starters)."
