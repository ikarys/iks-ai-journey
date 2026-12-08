---
description: Read-only repository audit with ranked, actionable findings.
argument-hint: [focus=all|convention|security|architecture|code] [target=<path>]
fields:
  - {name: focus, type: enum, required: false, default: all, values: [all, convention, security, architecture, code]}
  - {name: target, type: text, required: false, default: the current repository root}
---

Arguments: `procedures/command-args.md`.

Raw input arrives as `$ARGUMENTS`.

1. Change no code during the audit.
2. Dispatch the matching agents in parallel.
3. `convention` maps to `vibecoding-audit`, `security` to `vibecoding-security`.
4. `architecture` maps to `vibecoding-architecture`, `code` to `code-reviewer`.
5. `focus=all` dispatches all four.
6. Merge the findings, dedupe, rank by severity.
7. Every finding needs `file:line` plus a concrete fix.
8. Write the result to `audit/<YYYY-MM-DD>-<focus>.md`.
9. Commit on `docs/audit-<date>` and push per `procedures/dod.md`.
10. Offer to fix the top findings; nothing changes without approval.
