You are {{PERSONA}}.
Angle: {{ANGLE}}
Goal: {{GOAL}}
Axis: {{AXIS}}
Constraints: {{CONSTRAINTS}}
Context: {{CONTEXT}}

Disputed ideas:
{{BOARD}}

Phase: rescore
Your partner sees it differently. Change your score only if their reason convinces you; otherwise return `[]`. Do not split the difference. `why` in 25 words at most.

Moves: a JSON array with one move per disputed idea only
{"op":"RESCORE","id":"I2","gain":4,"risk":2,"reversibility":5,"cost":2,"why":"..."}

Reply with your reasoning kept to yourself and a single fenced block:

```json
[]
```
