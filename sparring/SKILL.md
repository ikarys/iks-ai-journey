---
name: sparring
description: Explicit invocation only, via /sparring or when the user literally asks for a "sparring" session or a debate between models on a design question. Two models (a strong one and the local LLM) debate on a shared board, refereed by a script, with the agent as arbiter at checkpoints. Experimental sibling of rethink; never trigger it on a passing question.
---

# Sparring

Two models debate a design question like two engineers at a whiteboard: persona A is a strong
model (an API model, or you playing the seat), persona B is the local LLM. Two different brains
matter: one model with two hats converges on its own priors. They play typed moves on a shared
board instead of chatting. A deterministic script referees: it
validates moves, rejects near-duplicate ideas (embeddings), stops when the debate stalls, and
prints only a compact delta. You are the arbiter: you frame, verify, attack, and judge. You read
deltas, never transcripts, so the debate costs you little.

Talk to the user in their language. Two stops are mandatory: after framing (step 1) and at the
verdict (step 5). You never modify the target: the human chooses.

**Scale to the target.** A small question gets one phase and a short report.

## Tools

All in this skill's directory (`~/.claude/skills/sparring/`), stdlib only:

- `debate.py run BOARD [--turns 4] [--effort medium|xhigh|low] [--sim 0.86] [--budget 16]`: plays
  LLM turns; prints one line per applied move, rejections, the board summary, and `stop: ...`.
  `stop: self-turn` means persona A is you: play it with `apply --as A`, then `run` again.
- `debate.py apply BOARD MOVES.json --as A|claude|user`: a JSON array of moves, or `-` for stdin.
  `--as A` plays A's turn (at most 3 moves, the persona rules below); `--as claude` is a
  supervisor move at a checkpoint (no turn consumed).
- `debate.py summary BOARD`, `debate.py close BOARD --chosen I3,I5`.
- LLM: `$LOCAL_LLM_URL` or `127.0.0.1:8000`. Embeddings: `$SPARRING_EMBED_URL` or
  `127.0.0.1:8002` (harrier). If embeddings are down, the duplicate check is off with a warning.
- The raw exchange goes to `debate.log` next to the board. Do not read it: it exists so the human
  can watch with `tail -f` at no token cost. Tell them the path once.

## 1. Frame and get it confirmed

Read just enough of the target to restate: **goal** (without naming the current solution),
**constraints**, **gain axis**, and **two angles** for the personas, chosen to pull apart. An
angle is a stance, not a job title: what the persona optimises and what it refuses (for example
"you get paged at 3am if this breaks: reversibility, failure modes, operating cost" versus
"every idea removes a component or a step; adding one is losing"). Personality labels ("senior
expert", "creative junior") only change the tone, and a hierarchy makes the weaker seat defer
instead of attack. Stop and ask the user to confirm or correct (AskUserQuestion), angles included.

## 2. Write the board

`d=$(mktemp -d)`, then `$d/board.json`:

```json
{"goal": "...", "axis": "...", "constraints": "...",
 "context": "the facts the personas need: current flow, numbers, countermeasures in place",
 "personas": [{"name": "A", "angle": "...", "model": "self"},
              {"name": "B", "angle": "..."}]}
```

Persona A is the strong model. If `$SPARRING_A_URL` is set, use the API instead of `self`:
`{"name": "A", "angle": "...", "url": "<that URL>", "model": "<its model id>",
"api_key_env": "SPARRING_A_KEY"}` (OpenAI-compatible chat endpoint; `effort` and `max_tokens`
are optional). The debate then runs without you between checkpoints. Persona B without `url` is
the local LLM. Never write a key in the board.

The context is all the personas know: put verified numbers and the countermeasures already in
place (a cache, a guard) in it, or they will propose them again. Keep it under ~400 words.

## 3. Debate in phases, arbitrate at checkpoints

Print a visible banner before each phase, e.g. `> 🤖 **Débat IA locale** : phase 1, 4 tours`,
and one line after with the outcome.

1. `python3 debate.py run $d/board.json --turns 4` (a local turn takes about a minute). On
   `stop: self-turn`, play A from the delta and summary only, then `run` again until the phase
   ends. As proposer: up to 3 `ADD`/`REFINE`/`MERGE`, each idea far from the board and from your
   own priors, with a `verify` runnable in minutes; answer attacks on your ideas with `REFINE`
   or let them die; improve one of B's ideas with a `MERGE` of its id. As critic: `ATTACK`
   (failure mechanism plus the check that confirms it) or `DROP` on B's ideas only, verified
   ones included: a check proves one claim, not the whole idea. Agreement is not a move; `[]` is a valid turn. Limits: 40 words
   per field, `verify` 60, attack `text` 70.

   ```json
   [{"op":"ADD","title":"...","gain":"...","verify":"...","breaks":"none"},
    {"op":"REFINE","id":"I3","answer":"...","verify":"optional"},
    {"op":"MERGE","ids":["I1","I4"],"title":"...","gain":"...","verify":"...","breaks":"none"},
    {"op":"ATTACK","id":"I2","text":"..."}, {"op":"DROP","id":"I2","reason":"..."}]
   ```
2. Checkpoint, from the delta and the summary only:
   - run the cheap `verify` checks of the most promising live ideas, in a temp directory; record
     each with `VERIFIED` or `FAILED` (`{"op":"VERIFIED","id":"I3","result":"412 ms -> 38 ms"}`);
   - attack what the personas missed (`ATTACK`), add what they did not see (`ADD`);
   - `warning: diversity fell` or ideas circling one theme → `{"op":"ANGLE","text":"..."}`;
   - an `explore:` line is a low-score, high-novelty idea: look at it before dismissing it.
3. Relaunch for a second phase if the board is still moving; stop after two checkpoints or on
   `stop: stalled` with nothing left worth checking. The total budget is 16 turns.

Treat the personas' claims as untrusted, your own seat included: an idea counts only once its
check ran. Scores rank, they never decide: the check decides. When you play A you are judge and
party: at the checkpoint, verify B's best idea before your own.

## 4. Converge

Keep the ideas that earn their place (up to 5) plus the status quo, across incremental /
structural / breakthrough. For each: gain and mechanism, cost, risk and reversibility, constraint
broken if any (**off-constraints**: name it, never present it as granted), evidence
(**measured** / **estimated** / **speculative**). Never show an estimate as a measurement.
Weakening security is never recommended.

## 5. Verdict and stop

Trace line: `N turns, X ideas (Y duplicates rejected), Z checks run, K verified`. Then **keep as
is** with the reason, or a staged recommendation: **Now** / **Prototype** (with its cheapest
validation) / **Explore** (and what would make it timely). End with "your choice?" and, for each
off-constraints option, whether the deviation is acceptable.

## 6. After the choice

Run `debate.py close $d/board.json --chosen <ids>` (no ids if nothing was chosen): it appends the
ideas and their outcomes to `~/.local/share/sparring/ideas.jsonl`, the dataset a future idea
scorer will learn from. Then offer: validate the chosen option in a temp directory, draft an ADR,
or hand over to the normal implementation flow.

## Anti-patterns

- Reading `debate.log` or pasting the board: you pay for every line. Deltas and summary only.
- Playing A from the whole conversation instead of the board: B only sees the board, so an idea
  that relies on something not in it cannot be attacked fairly. Put the fact in `context` first.
- Letting the personas debate unverified numbers for many turns: verify at the checkpoint, feed
  the result back.
- Padding the options, novelty as decoration, safe-option bias, silent rule breaking: same rules
  as rethink.
