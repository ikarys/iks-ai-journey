---
description: Turn a correction into a durable rule in the right file.
argument-hint: [rule=<text>]
fields:
  - {name: rule, type: text, required: false}
---

Arguments: `procedures/command-args.md`.

Raw input arrives as `$ARGUMENTS`.

1. State the rule as one imperative sentence, plus a one-line why.
2. Missing `rule`? Derive it from the latest correction and show it.
3. A fact or preference about the user goes to central memory per `procedures/memory.md`; stop.
4. Project-only rules go to that project's `AGENTS.md` or `.agents/rules/<topic>.md`.
5. Cross-project rules go to the agent-config repository holding the global instructions.
6. Cannot locate it? Ask the user.
7. There, a principle belongs in global `AGENTS.md`, which has a hard size budget.
8. Prefer a procedure: step-by-step practice goes to `procedures/<topic>.md`.
9. Technology specifics go to `rules/<tech>.md`; design taste to `TASTE.md`.
10. Dedup: search the target file and its siblings for the same or a conflicting rule.
11. Existing match → refine it in place. Conflict → show both, ask which wins.
12. Show the proposal: target file, diff, reason. Wait for the user's OK.
13. That OK is the only gate.
14. On OK, branch `docs/learn-<slug>` there, apply, run its checks (`just check` when present).
15. Commit `docs(rules): ...` with the why in the body, push per `procedures/dod.md`.
16. A rule changing a recorded policy also gets an ADR.
17. Report the file and branch in one or two lines.
