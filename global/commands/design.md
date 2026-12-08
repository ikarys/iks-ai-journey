---
description: Design before code — spec, rejected alternatives, ADR when needed.
argument-hint: name=<slug> problem=<text> [constraints=<text>]
fields:
  - {name: name, type: slug, required: true}
  - {name: problem, type: text, required: true}
  - {name: constraints, type: text, required: false}
---

Arguments: `procedures/command-args.md`.

Raw input arrives as `$ARGUMENTS`.

1. Write no implementation code here.
2. Read the relevant code and docs first.
3. Ask clarifying questions one round at a time, each with a recommended option.
4. Propose 2-3 approaches with trade-offs and a recommendation.
5. After the user picks, write `.agents/specs/<YYYY-MM-DD>-<name>.md`.
6. The spec holds context, decision, rejected alternatives, plan in independent steps, verification.
7. Policy or architecture decisions also get an ADR via the `adr` skill in `docs/adr/`.
8. Commit and push the spec per `procedures/dod.md`.
9. Stop; implementation is a separate `/feat`.
