---
description: Implement a feature end to end, from traced code to passing tests.
argument-hint: name=<slug> goal=<text> [scope=<paths or area>] [ui=yes|no]
fields:
  - {name: name, type: slug, required: true}
  - {name: goal, type: text, required: true}
  - {name: scope, type: text, required: false}
  - {name: ui, type: bool, required: false, default: no}
---

Arguments: `procedures/command-args.md`.

Raw input arrives as `$ARGUMENTS`.

1. Branch `feat/<name>`.
2. Read the code inside `scope`, or the whole area when it is empty.
3. Trace the flow end to end before writing any plan.
4. Apply the `AGENTS.md` workflow; the plan gate only if non-trivial.
5. Write backend tests alongside the code.
6. When `ui=yes`, run `procedures/ui-check.md`.
7. Finish per `procedures/dod.md`.
8. Report per `procedures/report.md`.
