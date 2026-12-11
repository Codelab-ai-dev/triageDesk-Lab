@AGENTS.md

# Claude Code notes

- The rules in `AGENTS.md` (imported above) apply in full. Do not duplicate
  them here; edit `AGENTS.md` instead.
- Run commands through the Bash tool with Docker Compose only; use `exec -T`
  because the tool has no TTY.
- Read files with the Read tool before editing them, and prefer Edit over
  rewriting whole files.
- Use plan mode or a short written plan before changes that span several
  files or touch settings, migrations or dependencies.
- Subagents inherit these rules. Give them an explicit scope and do not let
  them run destructive commands.
