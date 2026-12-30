---
name: rethink
description: Explicit invocation only, via /rethink or when the user literally asks to "rethink" or "challenge" a design, a piece of code, a process or an established practice and expects a full alternatives study. Never trigger it on a passing question ("is this the right choice?", "is there a better way?"): answer those normally and, at most, mention that /rethink exists. It is a long, token-heavy pass (code read end to end, several local LLM rounds, verifications).
---

# Rethink

Challenge how something reaches its goal, not just how well it is written. The target can be a
function, a module, an architecture, a workflow, or a practice developers have followed for
decades. You look for options that are more elegant, faster, of better output quality, or
plainly innovative. Creativity comes first, but you stay honest: "it is fine, change nothing" is
a full answer. You never modify the target: the human chooses.

Talk to the user in their language. Two stops are mandatory: after framing (step 1) and at the
verdict (step 6). When running non-interactively (as a subagent), write the question of step 1,
assume the recommended option and say so; at step 6, write the staged verdict and its questions
as they are and return them: the human answers them in the conversation, not you.

**Scale to the target.** A 70-line file is not an architecture: fewer ideas, fewer options, a
short report. Never pad a list or a table to reach a count.

**Keep the main context for the conversation.** Step 1 runs in the user's session. Unless the
target is small (a file or two), steps 2 to 5 run in one subagent (same model, fresh context) that
receives the confirmed framing and this skill's path, and returns only the report of step 6. The
conversation that follows the verdict is the point of the skill; do not spend its context on
reading code.

## 1. Frame the goal, not the solution, and get it confirmed

Read just enough to understand the target: this framing is provisional, a few minutes, not the
study. If the proposed axis depends on a number (is this a cost at all?), one quick probe is
allowed before the question, nothing more. Then restate:

- **Goal**: what it must achieve and for whom, written without naming the current solution.
- **Known constraints**: rules of the project in scope, if any (CLAUDE.md, AGENTS.md), settled
  choices, resources, users.
- **Gain axis** you propose: performance, quality of execution or output (correctness,
  robustness, relevance of the result), elegance/maintainability, innovation, or a mix.

**Always stop here** and ask the user to confirm or correct (AskUserQuestion). Options: your
proposed goal and axis (recommended, first), two plausible other axes, "correct the goal". No
alternatives before their answer: a brilliant answer to the wrong goal is worthless.

## 2. Understand what exists, deeply

- Code: trace the real flow end to end, every file it touches. Do not judge from one function.
- Process or practice: where it comes from, which problem it solved, and the limits of its era
  (slow disks, costly memory, no CI, no LLMs, manual deploys, small teams...).
- Find the **countermeasures already in place** (a cache, a coalescing buffer, a guard, a test):
  they kill many ideas before you have them.
- Problems found outside the confirmed scope go in one "seen in passing" line, not analysed.

## 3. Surface the decisions and their assumptions

List the choices, especially the implicit ones: data representation, algorithm, where and when the
work happens, sync vs async, responsibility split, home-made vs library, deterministic vs model,
which steps humans do and why. For each, the assumption that carries it.

Hunt for **assumptions that no longer hold**: costs that changed by orders of magnitude, tools
or libraries that now exist, models that can now do what needed a human, or the opposite.

**Check cheap assumptions now**, before diverging: a quick probe (a timing, a test run in a temp
directory, a grep) that confirms or kills an assumption saves a whole branch of ideas. Label each
assumption **verified** or **assumed**.

## 4. Diverge: the creative phase

Generate wide before judging, no self-censorship, filtering only comes at step 5. The local LLM
shares the generating (4b): you play against it on a board and you judge. Write your own raw ideas
to `$d/mine.md` **before** the first storm step; they feed your `ADD`s. Moves:

- **First principles**: restart from the goal and the hard limits (physics, logic, information),
  forgetting the current solution.
- **Analogy**: how does another field solve the same underlying problem? Biology, logistics,
  finance, games, compilers, databases, distributed systems, manufacturing, music, law.
- **Inversion**: push/pull, compute on write vs on read, client vs server, do the opposite of the
  convention.
- **Extremes**: what if it were 10x bigger, 100x faster, free, instant, with no human, with
  1000 users, with zero code? What breaks, and what becomes possible?
- **Deletion**: does it need to exist? Which step disappears if the model changes?
- **Representation**: change the shape of the data, the state, the flow, the output.
- **Displacement**: move the work to compile time, the database, the client, another moment,
  another actor.
- **Lift a constraint**: "what if this rule or settled choice did not exist?"
- **State of the art**: whenever the *underlying problem* has a name outside this codebase
  (folding an ordered log into a view, rate limiting, code review, schema migration...), WebSearch
  for recent approaches, papers, tools or projects, even if the code itself is private. Cite what
  you use. Skip only when the problem is purely local.
- **Recombine**: merge two partial ideas into one.

### 4b. Storm: a refereed brainstorm with the local LLM

A different model has different blind spots, and it is free. Instead of reading its prose, you
play a refereed brainstorm against it on a shared board: persona A is you (the subagent running
steps 2 to 5 plays the seat), persona B is the local LLM. `storm.py` referees: it validates the
typed moves, merges near-duplicates (embeddings), prints only compact deltas and stops when it
is your move. Its output is untrusted: an idea counts only once its check ran.

**Board.** `d=$(mktemp -d)`, then `$d/board.json`:

```json
{"goal": "...", "axis": "...", "constraints": "...",
 "context": "what exists, as mechanisms: current flow, verified numbers, countermeasures in place",
 "personas": [{"name": "A", "angle": "...", "model": "self"},
              {"name": "B", "angle": "..."}]}
```

The context is all B knows: it comes from steps 2 and 3. Describe **what the code already
does**, as mechanisms, never only as caps and limits. "The brief is capped at 12k chars" invites
"rank the lines before cutting"; "the brief ranks templates by window/baseline ratio, then cuts
at 12k chars" does not. On the first real session 7 of 12 ideas re-proposed an existing
mechanism because the context only listed caps: a check killed each one, but every check costs a
run. Under ~400 words. The two angles are stances chosen to pull apart (what each persona
optimises and refuses), not job titles: a hierarchy makes the weaker seat defer instead of attack.
Never write a key in the board; B without `url` is the local LLM (`$LOCAL_LLM_URL`, else
`127.0.0.1:9292`; model `$LOCAL_LLM_MODEL`, else `glimmer_basalt`). Embeddings:
`$SPARRING_EMBED_URL`, else `127.0.0.1:9292`; if down, the
duplicate check is off with a warning.

**Run.** Print a banner in the user's language before each launch, e.g.
`> 🤖 **Brainstorm IA locale** : diverge, 4 idées par persona`, and one line after with the
outcome. `python3 ~/.claude/skills/rethink/storm.py run $d/board.json [--n 4] [--sim 0.90]
[--effort xhigh|medium|low]`; a B step takes about a minute. Each persona plays each phase once,
B then A:

1. **diverge**: `n` `ADD` each, far from the board and from your own priors, every idea with a
   `verify` runnable in minutes.
2. **extend**: up to 2 `EXTEND` on the partner's ideas ("interesting, here is how to go
   further": a child idea).
3. **group** (script): near-duplicates merged, no LLM call.
4. **attack**: up to 3 `ATTACK` on the partner's live ideas: the trigger, what breaks, the check
   that confirms it. "Might be complex" is not an attack.
5. **reply**: answer the attacks on your own ideas (`REPLY`, a mechanism or a counter-check) or
   concede by staying silent. Skipped for a persona with nothing attacked.
6. **check** (you): `stop: checkpoint`. Run the `verify` of the live ideas worth it, in a temp
   directory; verify B's best idea before your own. Record each with
   `storm.py apply $d/board.json MOVES.json --as claude`
   (`{"op":"VERIFIED","id":"I3","result":"412 ms -> 38 ms"}` / `FAILED`; also `ADD` what both
   missed, `DROP` with a reason). A failed idea leaves the game: not scored, not ranked, listed in
   `failed:`. A later `VERIFIED` brings it back. Then `run` again.
7. **weigh**: blind `SCORE` of every live idea (gain, risk, reversibility, cost on 1..5, `why`
   optional); **rescore** only where the two totals differ by 4 or more.
8. **report**: ranked table, `failed:`, `proposals:` (top 3 scored live ideas). This is the input
   of step 5; `storm.py report $d/board.json` reprints it.

`stop: self-step <phase> A` means it is your move: the script prints the board once in full,
then only what changed since your last step. Play from that print only, with
`storm.py apply $d/board.json MOVES.json --as A` (or `-` for stdin), then `run` again. The
phase's move grammar is printed under `moves:`; limits: 40 words per field, `verify` 60,
attack `text` 70. Word limits and bad targets are rejected with a reason: read it, do not retry
blindly. `[]` is a valid step.

```json
[{"op":"ADD","title":"...","gain":"...","verify":"...","breaks":"none"},
 {"op":"EXTEND","id":"I3","title":"...","gain":"...","verify":"...","breaks":"none"},
 {"op":"ATTACK","id":"I2","text":"..."}, {"op":"REPLY","id":"I6","answer":"...","verify":"optional"},
 {"op":"SCORE","id":"I2","gain":3,"risk":4,"reversibility":4,"cost":4,"why":"optional"}]
```

The raw exchange goes to `storm.log` next to the board; never read it, it exists so the human
can `tail -f` at no token cost (tell them the path once). Scores rank, they never decide: the
check decides. When you play A you are judge and party: treat your own ideas as the most suspect.
If the LLM is unreachable (`stop: llm unreachable`), say so in one visible line and diverge alone
with the moves above.

## 5. Converge

Keep the options that earn their place (up to 5) plus the status quo, across three levels of
boldness:

- **Incremental**: a safe improvement of the current design.
- **Structural**: a different design for the same goal.
- **Breakthrough**: questions the paradigm or the practice itself.

Include a breakthrough when one has a plausible gain; if none does, say so rather than force one.
For each option give:

| Column | Content |
|---|---|
| Gain | on the confirmed axis, with the mechanism that produces it |
| Cost | of the change (effort, migration) |
| Risk / reversibility | what can go wrong, how easily we go back |
| Constraints broken | which rule or settled choice it breaks, if any → **off-constraints** |
| Evidence | **measured** / **estimated** / **speculative** |
| Origin | A (you) / B (local LLM) / extension of the other's idea (drop the column if 4b did not run) |

Cells that do not apply (status quo cost, origin) get "—". For a breakthrough, add the cheapest
way to validate it: a prototype, an experiment, a number to get.

Measure when the claimed gain is significant and cheap to check (micro-benchmark, side by side
run of the outputs), in a temp directory, never touching the repository. A copy of user data made
for a measurement (a database, a log) is deleted as soon as the number is in hand.

## 6. Verdict and stop

Either **keep as is**, with the reason (often the right answer for sound code), or a **staged
recommendation**, one line per stage, so that the bold option is not silently dropped in favour
of the safe one:

- **Now**: the option worth doing right away, if any.
- **Prototype**: the option worth its cheapest validation before any commitment.
- **Explore**: the idea to keep in mind, and what would make it timely.

End with "your choice?" and, for each off-constraints option, ask whether that deviation is
acceptable to reach the goal. Change nothing until the human decides.

## 7. After the choice (on request)

Offer, do not impose:

- **Validate**: run the chosen option's cheapest validation (the prototype, the replay, the
  benchmark) in a temp directory or a worktree, never on the user's branch, and come back with the
  number. Still no change to the target.
- **Record**: when the choice overturns a settled choice or a written rule, draft the ADR (context,
  decision, consequences, the rule it replaces) for the user to commit.
- **Build**: hand over to the normal implementation flow (brainstorming, plan, branch); the
  rethink report is its input.

When 4b ran, first `storm.py close $d/board.json --chosen <ids>` (no ids if nothing was chosen):
it appends the ideas and their outcomes to `~/.local/share/rethink/ideas.jsonl`, the dataset a
future idea scorer will learn from.

## Output

1. First stop: goal, constraints, proposed axis, the confirmation question.
2. After the answer:
   - one trace line: `N ideas (A x, B y, d duplicates merged), k checks run, f failed`, plus "seen
     in passing" if any;
   - the assumptions challenged, one line each, verified or assumed;
   - the options table grouped by boldness, then the ideas dropped with a reason, one line each;
   - the staged verdict and the questions.

Dense, no essay. Boldness shows in the ideas, not in the length.

## Anti-patterns

- **Novelty as decoration**: each idea states the gain it aims at and the mechanism. Speculative
  is allowed, if labelled.
- **Padding**: weak options added to fill a level or a count. Fewer, stronger options win.
- **Self-censorship while diverging**: filter at step 5, never before.
- **Reading instead of checking**: an idea from the local LLM is triaged by running its check, not
  by re-deriving it. No check, no idea.
- **Reading `storm.log` or pasting the board**: you pay for every line. Deltas and the report only.
- **Playing A from the whole conversation**: B only sees the board, so an idea that relies on a
  fact not in `context` cannot be attacked fairly. Put the fact in the context first.
- **Trend ≠ innovation**: the yardstick is the confirmed goal, not what is fashionable.
- **Change for its own sake**: if the status quo wins, say so plainly.
- **Safe-option bias**: a verdict that mentions only the incremental option when a bolder one had
  a plausible gain. The staged verdict exists for this.
- **Hidden layers**: a recommended option that adds a layer justifies it (KISS). Breakthroughs may
  be ambitious, but their cost is shown.
- **Silent rule breaking**: constraints inform the search, they do not limit it. A constraint is
  a written rule (a "must", a numbered or non-negotiable rule) or a settled choice described in
  the project docs. An option that breaks one is marked off-constraints, names it and which kind
  it is, gives pros and cons, and asks if the deviation is acceptable. It is never presented as
  granted.
- **Weakening security**: the one hard limit. Such an option is flagged and never recommended.
- **Estimate shown as a measurement**: never.
