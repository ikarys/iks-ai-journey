# rethink

A design-critique skill. It challenges *how* something reaches its goal, not just how well it is written. The target can be a function, a module, an architecture, a workflow, or a practice developers have followed for decades.

"Keep it as is" is a full answer. It never modifies the target: the human chooses.

## When it runs

Explicit invocation only (`/rethink`, or a literal request to "rethink" or "challenge" something). It is a long, token-heavy pass: code read end to end, local LLM rounds, verifications. A passing "is there a better way?" does not trigger it.

## What it does

1. **Frame** the real goal, constraints and gain axis (performance, output quality, elegance, innovation), then **stop** for the human to confirm or correct.
2. **Understand** the existing flow end to end and the countermeasures already in place.
3. **Surface** the decisions and their assumptions; check the cheap ones right away (verified / assumed).
4. **Diverge** with creative moves (first principles, analogy, inversion, extremes, deletion, state of the art...). A local LLM acts as a second creative voice: two blind, angled divergences in parallel, then one cross-challenge of the shortlist. Each idea carries a runnable check; ideas are triaged by running checks, not by reading.
5. **Converge** on up to 5 options plus the status quo across incremental / structural / breakthrough, with gain, cost, risk, constraints broken, evidence (measured / estimated / speculative) and origin.
6. **Verdict** (keep as is, or staged: now / prototype / explore) and **stop**. An option that breaks a project rule is flagged, with pros and cons, and the human is asked whether the deviation is acceptable. Weakening security is never recommended.
7. On request: validate in a temp directory, draft an ADR, or hand over to the implementation flow.

## Files

| File | Role |
|---|---|
| `SKILL.md` | The method. |
| `prompts/diverge.md` | Template for the blind divergence calls. |
| `prompts/challenge.md` | Template for the cross-challenge call. |
| `ask_local.py` | Sends one prompt to an OpenAI-compatible local LLM, writes the answer to a file (stdlib only). |

## Local LLM

`ask_local.py [--effort xhigh|high|medium|low] PROMPT_FILE OUT_FILE`. Endpoint: `$LOCAL_LLM_URL`, else `127.0.0.1:8000`, else the Windows host seen from WSL. Exit 2 if no endpoint answers (the skill then continues alone), 3 if the model returns no content (the skill retries once at `--effort medium`).

## How it was checked

Blind tests where an agent only reads `SKILL.md`: a sound file (verdict "keep as is"), a questionable module (a real bug found), an established non-code practice (a credible breakthrough with a way to validate it), and a control run on a streaming buffer. The control run showed that four parallel divergences mostly duplicated each other, hence two plus a challenge.
