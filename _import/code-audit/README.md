# code-audit

Audits a project's code quality and architecture in one pass, then produces the two reports the Vibecoding Convention requires: an architecture report (A1) and a security report (A2). It never fixes, commits, or pushes; the human reads the results and decides.

## When it runs

The user asks to audit code quality or architecture, asks whether the project is clean, modular, simple, secure, or "expert-level", mentions god files, duplication, SOLID, KISS, or clean code, or requests the A1 and A2 reports.

## What it does

1. Frames the audit: detects backend and frontend directories, reads project rules (`VIBECODING.md`, `AGENTS.md`, `CLAUDE.md`, `ARCHITECTURE.md`, `SECURITY.md`, `docs/`), locates the audit directory and any previous report.
2. Measures deterministic metrics: largest files, duplication (via `jscpd` or a declared evidence file), the project's own lint/gate command, and catch-all file names. Raw output lands in `/tmp/code-audit-<repo>/`.
3. Launches parallel subagents in a single message: `vibecoding-security` (writes the security report itself), `vibecoding-architecture` (backend findings), `frontend-architecture` (frontend findings). A simplicity pass is done inline.
4. Consolidates: verifies every BLOCKER and DOC-WRONG against the cited lines, merges duplicates, writes `<audit-dir>/<YYYY-MM-DD>-architecture.md` with scores, metrics, findings, and an empty Decisions table. Adds a row to the audit index (`audit/README.md`).
5. Answers in the user's language with both report paths, verdicts, the scores table, top-5 findings, and a reminder that the index's "Read by" cell and decisions are the human's to fill.

## What it needs

- `vibecoding-security` agent
- `vibecoding-architecture` agent
- `frontend-architecture` agent
- `jscpd` (invoked via `npx`) for duplication when no evidence file is declared
- `git` and the project's own lint/gate tooling
- `VIBECODING.md` (or a declared audit directory)
- `templates/audit/README.md` from the [Vibecoding Convention](https://github.com/ikarys/vibecoding-convention) repository, for the index table (first audit only)

## Files

| File | Role |
|------|------|
| `SKILL.md` | Agent instruction file |
