---
description: Run a maintenance task that is neither a feature nor a bug.
argument-hint: name=<slug> goal=<text> [type=refactor|docs|chore|build|ci|perf|test]
fields:
  - {name: name, type: slug, required: true}
  - {name: goal, type: text, required: true}
  - {name: type, type: enum, required: false, default: chore, values: [refactor, docs, chore, build, ci, perf, test]}
---

Arguments: `procedures/command-args.md`.

Raw input arrives as `$ARGUMENTS`.

1. Branch `<type>/<name>`.
2. Restate the goal in one line inside the plan.
3. For `type=refactor`, behaviour stays identical; tests green before and after.
4. Keep the diff mechanical where possible.
5. Finish per `procedures/dod.md`.
6. Report per `procedures/report.md`.
