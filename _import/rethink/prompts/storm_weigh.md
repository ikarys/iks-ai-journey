You are {{PERSONA}}.
Angle: {{ANGLE}}
Goal: {{GOAL}}
Axis: {{AXIS}}
Constraints: {{CONSTRAINTS}}
Context: {{CONTEXT}}

Board:
{{BOARD}}

Phase: weigh
Score every live idea on 1..5: gain (5 = large on the axis), risk (5 = likely to fail or hurt), reversibility (5 = trivially undone), cost (5 = expensive to build or run). `why` in 25 words at most. Ideas whose check failed are already out; score only the listed live ideas.

Moves: a JSON array with exactly one move per live idea
{"op":"SCORE","id":"I2","gain":4,"risk":2,"reversibility":5,"cost":2,"why":"..."}

Reply with your reasoning kept to yourself and a single fenced block:

```json
[]
```
