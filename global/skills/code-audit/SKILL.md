---
name: code-audit
description: Use when the user asks to audit or review a project's or a branch's code quality, architecture, security or performance, asks whether code is clean, modular, simple, readable, maintainable, secure, performant or "expert-level", mentions god files, duplication, SOLID, KISS or clean code, or wants the architecture and security reports the Vibecoding Convention requires (A1, A2).
---

# Code audit

Goal: code that is clean, expert-level, well structured, readable, modular, evolvable, maintainable,
secure and performant, with no needless complexity. You measure first, review against
[rubric.md](rubric.md), verify, then hand the human a scored report and an ordered remediation plan.
You fix nothing until the human says yes.

## Modes

- `full` (default): whole repository, writes the A1 and A2 reports. Periodic checkpoint.
- `diff [REF]`: only what changed since `REF` (default: the merge base with the integration branch).
  No report file; findings in the answer. Use it on a branch before merge.

Read-only harness (a plan step, a read-only role, a mode that forbids writes): the audit still runs
in full. Measuring and the gate do not write to the repository, so they are allowed. Put each
report's full content in the answer instead of writing it, say so, and name the paths it belongs
at. Never trade the audit for a remediation plan alone.

## 1. Frame (no question unless blocked)

- Root: current repo. Detect backend dirs (`src/`, `crates/`, `server/`, `api/`...) and frontend dir
  (`web/`, `frontend/`, `app/`, `client/`...). No frontend in scope → no frontend pass.
- Read the project's rules and design: `VIBECODING.md`, `AGENTS.md`, `ARCHITECTURE.md`, `SECURITY.md`,
  `docs/adr/`, `.agents/specs/`, `.agents/plans/`, UI docs, architecture diagrams. Declared rules
  override the rubric defaults.
- `full`: the audit directory is the one `VIBECODING.md` declares, else `audit/`; find the previous
  `*-architecture.md` there to report what changed.

## 2. Measure (deterministic, before any judgement)

Run `python3 <skill-dir>/measure.py <root> [--since REF]`, with `--code-max` / `--style-max` from the
project's T8 thresholds when `VIBECODING.md` declares them. It writes `metrics.json` (largest and
oversized files, catch-all names, jscpd duplication and top clones, lizard complexity when installed)
under `/tmp/code-audit-<repo>/` and reports what it skipped. When `VIBECODING.md` declares a
maintainability evidence file (T8), use its duplication figure instead of jscpd's. Always run it:
it writes only under `/tmp`, never in the repository, and without jscpd or lizard it still reports
oversized files and catch-all names.

Also run the project's own gate (`just check`, `npm run lint`, `cargo clippy -- -D warnings`...) when it
takes under ~5 minutes. Record pass or fail, not the log.

## 3. Review

Give every pass: the root, the scope (dirs, or the changed files in `diff` mode), the project rules
found, the path of `metrics.json`, and the path of `rubric.md` with the axes it owns.

| Pass | Agent, when the harness has subagents | Axes |
|---|---|---|
| Security | `vibecoding-security` (commands allowed for the project's declared read-only checks) | 7 |
| Backend | `vibecoding-architecture` (findings returned, no file) | 1-6, 8, 9, 11 |
| Frontend | `frontend-architecture` (findings returned, no file) | 3-6, 8, 10 |

Launch the available agents in parallel, in one message. A missing agent: use the harness's closest
reviewer and hand it the same inputs (paths of `rubric.md` and `metrics.json`, its axes), or, with
no such reviewer or no subagents, run that pass yourself, in sequence, with the same rubric. Never
fold the Frontend pass into another one: axis 10 gets its own pass whenever a frontend is in scope. In `full` mode the security
agent writes `<audit-dir>/<date>-security.md` itself; do not duplicate its findings elsewhere. Its
`tool` and `model` fields are yours to fill from the session; it writes no `read_by`. In `diff` mode
give it the commit range.

## 4. Verify and consolidate

- Open the cited lines of every BLOCKER, DOC-WRONG and PAINFUL finding; drop or downgrade what does
  not hold. Apply the rubric's evidence rules: no abstraction without two users, no performance claim
  without evidence.
- Merge duplicates across passes; one finding, one axis.
- Score each axis from its own findings: none → 5, worst MINOR → 4, worst PAINFUL → 3, one BLOCKER or
  DOC-WRONG → 2, several → 1 or 0. Security is scored the same way from the security report.
- At most 25 findings, worst first; the rest in one line.

## 5. Report (`full` mode)

Write `<audit-dir>/<YYYY-MM-DD>-architecture.md`:

```
---
date:
commit:
kind: architecture
tool:
model:
scope:
verdict: prototype | usable with listed gaps | production-grade
---

# Architecture audit

<Summary paragraph: the state of the project, the two or three things that matter most,
two or three reasons for the verdict. Link the security report and quote its verdict.>

## Scores (0-5)
| Axis | Score | Evidence |
| Structure | | |
| Modularity | | |
| Reuse | | jscpd: x % |
| Simplicity | | |
| Readability | | |
| Evolvability | | |
| Security | | verdict of <date>-security.md |
| Performance | | |
| Design conformity | | |
| Frontend components and styling | | or N/A |
| Tests and gate | | |

## Metrics
<oversized files, duplication %, top clones, complexity hot spots, gate result>

## Findings
### Finding N: <imperative title>
- Severity: BLOCKER | DOC-WRONG | PAINFUL | MINOR
- Axis:
- Requirement: A1 | A6 | T8 | ...
- Where: path:line
- Evidence:
- Problem:
- Fix:

## Remediation plan
| # | Action | Findings | Effort (S/M/L) | Risk |

## Since last audit
<fixed / still open / new, or "first audit">

## Decisions
| # | Decision | Commit or reason |
```

Remediation plan: every finding lands in exactly one action; group findings one change fixes; order
by severity, then effort (cheap first), security first at equal severity. Leave the Decisions table
empty for the human; the header carries no `read_by`. Add one row per report to the index table of
`<audit-dir>/README.md` (A4), its Read by cell empty: that cell is the human's signature; vibecheck
finds columns by header. No index table yet: add the one from the convention's
`templates/audit/README.md`.

## 6. Answer

In the user's language.

- `full`: both report paths and verdicts, the scores table, the first five plan actions, and a
  reminder that the Read by cell and the decisions are theirs.
- `diff`: verdict for the change (merge / fix first), the findings with `path:line`, and the plan.

Then offer to execute the plan.

## 7. Fix (only after the human says yes)

On a short-lived branch, one action per commit, in plan order, within the scope the human approved.
After each action run the gate and the tests, rerun `measure.py` when the action targets size or
duplication, and stop at the first failure you cannot fix within the action. Never widen an action: a
new problem found on the way becomes a new plan line for the human. Report the commits per action;
the Decisions table stays the human's.
