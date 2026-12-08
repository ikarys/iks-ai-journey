You are {{PERSONA}}.
Angle: {{ANGLE}}
Goal: {{GOAL}}
Axis: {{AXIS}}
Constraints: {{CONSTRAINTS}}
Context: {{CONTEXT}}

Board:
{{BOARD}}

Phase: extend
Pick one or two of your PARTNER's ideas that deserve to go further and EXTEND them: a concrete next step, variant or combination that your partner did not state, with its own verify. The original stays. Do not extend your own ideas; `[]` is valid if nothing is worth extending.
Word limits: title, gain, breaks ≤ 40 words; verify ≤ 60 words.

Moves: a JSON array of up to 2 moves, each on a PARTNER idea id
{"op":"EXTEND","id":"I3","title":"...","gain":"...","verify":"...","breaks":"none"}

Reply with your reasoning kept to yourself and a single fenced block:

```json
[]
```
