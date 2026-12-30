# rethink

A design-critique skill. It challenges *how* something reaches its goal, not just how well it is written. The target can be a function, a module, an architecture, a workflow, or a practice developers have followed for decades.

"Keep it as is" is a full answer. It never modifies the target: the human chooses.

## When it runs

Explicit invocation only (`/rethink`, or a literal request to "rethink" or "challenge" something). It is a long, token-heavy pass: code read end to end, local LLM rounds, verifications. A passing "is there a better way?" does not trigger it.

## What it does

1. **Frame** the real goal, constraints and gain axis (performance, output quality, elegance, innovation), then **stop** for the human to confirm or correct.
2. **Understand** the existing flow end to end and the countermeasures already in place.
3. **Surface** the decisions and their assumptions; check the cheap ones right away (verified / assumed).
4. **Diverge** with creative moves (first principles, analogy, inversion, extremes, deletion, state of the art...). The local LLM is a second creative voice in a refereed brainstorm (`storm.py`): both personas propose ideas on a shared board, extend each other's, a script merges near-duplicates (embeddings), they attack and reply, the agent runs the checks, then both score blind. Ideas whose check failed leave the ranking. The agent reads deltas, never transcripts.
5. **Converge** on up to 5 options plus the status quo across incremental / structural / breakthrough, with gain, cost, risk, constraints broken, evidence (measured / estimated / speculative) and origin.
6. **Verdict** (keep as is, or staged: now / prototype / explore) and **stop**. An option that breaks a project rule is flagged, with pros and cons, and the human is asked whether the deviation is acceptable. Weakening security is never recommended.
7. On request: validate in a temp directory, draft an ADR, or hand over to the implementation flow.

## Files

| File | Role |
|---|---|
| `SKILL.md` | The method. |
| `storm.py` | Brainstorm referee CLI: `run`, `apply`, `report`, `close` (stdlib only; LLM client, board IO and move parsing included). |
| `similarity.py` | Embeddings client, cosine, diversity. |
| `prompts/storm_*.md` | One prompt per storm phase (diverge, extend, attack, reply, weigh, rescore). |
| `test_storm.py` | Offline tests of the storm pipeline (fake LLM and embeddings): `python3 test_storm.py`. |
| `ask_local.py` | Sends one prompt to an OpenAI-compatible local LLM, writes the answer to a file (stdlib only). |

## Local LLM

`ask_local.py [--effort xhigh|high|medium|low] PROMPT_FILE OUT_FILE`. Endpoint: `$LOCAL_LLM_URL`, else llama-swap on `127.0.0.1:9292`, else the Windows host seen from WSL. Model: `$LOCAL_LLM_MODEL`, else `glimmer_basalt`. Exit 2 if no endpoint answers (the skill then continues alone), 3 if the model returns no content (the skill retries once at `--effort medium`).

Embeddings for the duplicate check: OpenAI-compatible `/v1/embeddings`, `$SPARRING_EMBED_URL`, else `127.0.0.1:9292`; model `$SPARRING_EMBED_MODEL`, else `harrier_oss_v1_270m_q8_0` (the duplicate threshold is calibrated for it). If it is down, the check is off with a warning.

## How it was checked

Blind tests where an agent only reads `SKILL.md`: a sound file (verdict "keep as is"), a questionable module (a real bug found), an established non-code practice (a credible breakthrough with a way to validate it), and a control run on a streaming buffer. The control run showed that four parallel divergences mostly duplicated each other, hence two plus a challenge.

Storm replaced the two blind divergences and the cross-challenge (2026-11-17):

- Offline tests cover every phase, move validation (word limits, own/partner targets, quotas, unknown ids), duplicate merging, the checkpoint, failed ideas leaving the ranking, the report and the dataset export.
- Duplicate threshold: 12 hand-labelled pairs of ideas with harrier (rewordings 0.81 to 0.93, related ideas 0.74 to 0.83). The threshold is the larger of `--sim` (default 0.90) and the board's mean similarity plus 0.08, because on a single-domain board every pair looks alike to the embedder. The sample is small: re-calibrate on real boards.
- Two real sessions: a Postgres test-database reset (10 ideas, checks on a real Postgres 16) and the Basile investigation pipeline (12 ideas, 10 checks, 7 failed because the context listed caps instead of mechanisms; hence the context rule in `SKILL.md`). Each cost the agent roughly 8 to 9k tokens, deltas only.
