# code-audit

Audits a project's or a branch's code for structure, modularity, reuse, simplicity, readability, evolvability, security, performance, design conformity, frontend styling and tests. It measures first, reviews against a written rubric, and hands back a scored report with an ordered remediation plan. It fixes nothing until the human says yes.

## When it runs

The user asks to audit or review code quality, architecture, security or performance, asks whether the code is clean, modular, simple, readable, maintainable, secure, performant or "expert-level", mentions god files, duplication, SOLID, KISS or clean code, or requests the Vibecoding Convention's A1 and A2 reports.

## Modes

- `full` (default): the whole repository; writes `<audit-dir>/<date>-architecture.md` (A1) and `<date>-security.md` (A2) and adds them to the audit index.
- `diff [REF]`: only the files changed since `REF`; findings in the answer, no report file. Meant for a branch before merge.

## What it does

1. Frames: detects backend and frontend directories, reads the project's rules and design documents (ADRs, specs, plans, diagrams).
2. Measures with `measure.py`: oversized files, catch-all names, duplication (jscpd), complexity (lizard when installed), plus the project's own gate.
3. Reviews against `rubric.md`: security, backend and frontend passes, as parallel subagents when the harness has them, inline otherwise.
4. Verifies the serious findings against the cited lines, scores 11 axes, writes the report and a remediation plan ordered by severity, then effort.
5. On the human's yes, executes the plan: one action per commit, gate and tests after each.

## What it needs

- `git`, Python 3.10+, the project's own gate tooling.
- Optional: `npx` (jscpd 5.4.3, duplication), `lizard` (complexity). Missing tools are skipped and reported.
- Optional agents: `vibecoding-security`, `vibecoding-architecture` (from the [Vibecoding Convention](https://github.com/ikarys/vibecoding-convention)), `frontend-architecture` (this repo).
- The convention's `templates/audit/README.md` for the audit index table (first `full` audit only).

## Files

| File | Role |
|------|------|
| `SKILL.md` | Agent instruction file |
| `rubric.md` | The yardstick: evidence rules, 11 axes, default severities |
| `measure.py` | Deterministic metrics, written to `/tmp/code-audit-<repo>/metrics.json` |
| `test_measure.py` | Self-check for `measure.py`: `python3 test_measure.py` |
