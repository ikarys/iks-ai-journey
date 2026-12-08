---
description: End a session so the next one resumes cold.
argument-hint: [note=<text>]
fields:
  - {name: note, type: text, required: false}
---

Arguments: `procedures/command-args.md`.

Raw input arrives as `$ARGUMENTS`.

1. Overwrite `.agents/STATE.md`; it is a snapshot, not a log.
2. Record: goal, branch, done with commits, in progress.
3. Then next steps in order, open questions, pending decisions.
4. Add how to verify, plus the `note` when given.
5. Keep it under ~40 lines; link specs and plans instead of copying.
6. Commit `docs(state): ...` and push the branch per `procedures/dod.md`.
7. Tell the user to run `/clear`.
8. Say the next session starts by reading `.agents/STATE.md`.
