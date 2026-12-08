# Delegation to a cheaper executor

Applies only if a cheaper executor is available, e.g. a local model behind an OpenAI-compatible API.
The machine-local file says where it is.

- Default way of working when an executor is available: the planner supervises, the executor writes.
- Reasoning models need a generous `max_tokens` (thousands), otherwise reasoning eats the budget and
  `content` comes back empty.
- Loop:
  - Frame the task with the user.
  - Write a precise brief: goal, constraints, output format.
  - Call the executor through a small script, save the output to a file, show only a tail or summary.
  - Review by excerpts or automated checks (tests, lint, format) rather than reading everything.
  - Send precise feedback back if wrong, otherwise present the result.
- Delegate drafts, code, refactors and summaries. Keep framing, review, hard reasoning and final
  decisions; one-line edits and small, tightly interlinked changes are done directly.
- When the executor is unsuited or has failed twice, hand code writing to a cheaper subagent model: the
  planner frames and reviews, the subagent writes. Say so with the same banner.
- Split big jobs into independent chunks. Prefer automated verification over re-reading.
- Visibility: a clearly visible one-line banner before each delegation, in the user's chat language, e.g.
  `> 🤖 **Delegated to <executor>**: <what>`; after the call, one line with the outcome (reviewed OK,
  sent back, done by the planner instead). Say so visibly when the executor is not used where it would
  apply.
- Do not ask the user each time whether to delegate; it is the default.
- Cost is counted in planner tokens only; the executor is free for the user.
