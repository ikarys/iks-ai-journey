---
description: Time-boxed exploration that answers exactly one question.
argument-hint: name=<slug> question=<text> [timebox=<text>]
fields:
  - {name: name, type: slug, required: true}
  - {name: question, type: text, required: true}
  - {name: timebox, type: text, required: false, default: one session}
---

Arguments: `procedures/command-args.md`.

Raw input arrives as `$ARGUMENTS`.

1. Branch `spike/<name>`.
2. Throwaway code is allowed; quality rules are relaxed here.
3. Never merge this branch.
4. Stop when the question is answered with evidence.
5. Evidence means a measurement, a working snippet, or a doc quote.
6. Also stop when the timebox expires.
7. Write `.agents/specs/<YYYY-MM-DD>-spike-<name>.md`.
8. Include question, answer, evidence, recommendation, and what a real implementation needs.
9. Commit and push the branch per `procedures/dod.md`.
10. Report per `procedures/report.md`; no merge.
