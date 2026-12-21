# LLM playbook

How to work with LLM agents so that they make me faster without making me worse. This page is for
me, not for the agents: it is a way of working, not a rule file.

## The core idea

Expert use is not a bigger setup. It is picking the right protocol for the kind of task. Most
failures come from applying the protocol of one kind to another: unattended autonomy on creative
work, a free-form answer on an analysis, no test on a feature.

The human stays the author of *what* and *how to check it*. The agent does *how*, and only when the
result can be checked.

## 1. Classify the task first

| Kind | Examples | Who decides | Autonomy | Protocol |
|---|---|---|---|---|
| Verifiable | bug, feature, migration, refactor | the tests | full | write "done when" and the test first, then let it run |
| Analysis | repository map, diagnosis, review, audit | the evidence | partial | every claim cites `file:line`; check the main claim myself |
| Creative | architecture, product, challenging a design | me | none | diverge, attack, decide; no code |

If I cannot write how the result will be checked, the task is not verifiable: do not leave the agent
alone with it.

## 2. Session hygiene

- One session, one deliverable. A context compaction means the task was too big: split it before,
  not after.
- State lives in files (`spec.md`, `decisions.md`, `STATE.md`), never in a long context. Each phase
  starts from a fresh session that reads those files.
- Stop rule: one hour, or a fixed budget, without a deliverable I accept, stop and rewrite the
  request. Do not keep pushing the same session.

## 3. Shape of a request

Five lines are enough:

- **Goal**: the outcome, not the activity.
- **Context**: the files and facts that matter, named.
- **Constraints**: what must not change.
- **Done when**: how the result is checked.
- **Deliverable**: format and size ("one page", "a diff under 200 lines").

## 4. Creative work

An LLM converges on the median solution, anchors on my framing and tends to agree with me. Asking
"what do you think of my architecture?" gets marginal improvements, not a challenge. Run it in
phases, one fresh session each:

| Phase | Ask | Deliverable | My part |
|---|---|---|---|
| 1. Diverge (one hour, no code) | 8 radically different concepts, each with what would kill it | one page each | keep 2 |
| 2. Attack | a pre-mortem ("in production for a year, it failed: why?"); a second, different model tears them down | objections | decide |
| 3. Specify | checkable criteria, including "how it differs from X" | `spec.md` | sign it |
| 4. Build | short sessions, one feature each, tests first | code | review |

To challenge an existing system: a **blind redesign**. Give the need and the constraints without the
current code or architecture, ask for three different designs, then compare them with mine. The gap
is the challenge. Feed real data (incidents, traces, metrics, user feedback) rather than a
description.

## 5. A portable setup (home and work)

- A short `AGENTS.md` per repository: build and test commands, traps, conventions the linter cannot
  see.
- Strict pre-commit and CI: the machine judges, not the model.
- A reviewer run as a separate agent, given the diff but not the author's conclusion.
- The three request templates below.
- Anything else (plugins, a large global instruction file) only if it beats the minimal setup on my
  own eval set.

## 6. Improve with evidence

- Keep 5 to 10 tasks I already solved, each with a hidden test from the real fix, as an eval set.
  Replay it when the setup or the model changes. Check that each test fails before the fix for the
  right reason, not because the environment is broken.
- After a failure, ask: wrong kind of task? vague criterion? session too long? Fix one rule, with
  `/learn`.

## Templates

### Verifiable

```text
Goal: <outcome>.
Context: <files>, <facts>.
Constraints: <what must not change>.
Done when: <test or command> passes; no file outside <area> changes.
Deliverable: a branch with the fix and its test; the test fails before the fix.
```

### Analysis

```text
Question: <one question>.
Scope: <directories or files>.
Rules: do not change code. Every claim cites file:line. Separate what you read from what you infer.
List what you did not read.
Deliverable: the answer in at most <N> lines, then the evidence.
```

### Creative

```text
Need: <problem, users, constraints>; do not look at <existing code or design>.
Ask: <N> radically different approaches. For each: one line on what it is, why it might win, what
would kill it. No recommendation, no code.
Deliverable: one page per approach.
```
