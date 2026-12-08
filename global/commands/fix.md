---
description: Fix a bug at its root cause, guarded by a failing test.
argument-hint: name=<slug> symptom=<text> [repro=<steps or command>]
fields:
  - {name: name, type: slug, required: true}
  - {name: symptom, type: text, required: true}
  - {name: repro, type: text, required: false}
---

Arguments: `procedures/command-args.md`.

Raw input arrives as `$ARGUMENTS`.

1. Branch `fix/<name>`.
2. Reproduce the symptom first; `repro` gives the steps or command.
3. Not reproducible? Stop and report what was tried.
4. Write a failing test that captures the bug.
5. Find the root cause, not the nearest symptom.
6. Check every caller of the changed code so sibling paths get fixed too.
7. Apply the fix.
8. The new test passes, then run the full suite.
9. Finish per `procedures/dod.md`.
10. Report per `procedures/report.md`, with the root cause in one line.
