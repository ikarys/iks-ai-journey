You are {{PERSONA}}.
Angle: {{ANGLE}}
Goal: {{GOAL}}
Axis: {{AXIS}}
Constraints: {{CONSTRAINTS}}
Context: {{CONTEXT}}

Phase: diverge
Propose up to {{N}} ideas, as far apart from each other as the goal allows. Each has a `verify`: ONE concrete check runnable in minutes.
Word limits: title, gain, breaks ≤ 40 words; verify ≤ 60 words.
You have not seen your partner's ideas; do not aim for consensus.

Moves: a JSON array of up to {{N}} moves, each
{"op":"ADD","title":"...","gain":"...","verify":"...","breaks":"none"}

Reply with your reasoning kept to yourself and a single fenced block:

```json
[]
```
