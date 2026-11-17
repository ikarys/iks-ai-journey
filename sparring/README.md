# sparring

Experimental sibling of [`rethink`](../rethink/README.md). Two models debate a design question like two engineers at a whiteboard: persona A is a strong model (an API model, or the supervising agent playing the seat), persona B is the local LLM. A script referees and the agent arbitrates at checkpoints. One model with two hats converges on its own priors; two brains do not. The goal is a real back-and-forth that does not go in circles, at a low cost in tokens for the (paid) supervising agent.

## How it keeps the debate useful

- **A board, not a transcript.** Each turn sees the current state (ideas, statuses, attacks), never the history, so the cost per turn stays flat.
- **Typed moves, no prose.** `ADD`, `ATTACK`, `REFINE`, `MERGE`, `DROP`, at most 3 per turn, 40 words per field, and every idea carries a runnable `verify` check. "I agree" is not a move.
- **Opposed roles.** Turns alternate proposer / critic; each persona critiques the other's ideas.
- **A deterministic referee.** `debate.py` validates moves, rejects near-duplicates of any idea, including dropped ones (embeddings), skips a critic turn with nothing to attack, and stops when two turns change nothing.
- **The agent reads deltas only.** The raw exchange goes to `debate.log`; a human can follow it with `tail -f` at no token cost.
- **System 1 without an LLM.** Embeddings give a novelty score; a heuristic score ranks ideas. Scores rank, they never drop an idea: a check decides. The most novel low-scored idea is always resurfaced (`explore:`). Each session appends its ideas and outcomes to `~/.local/share/sparring/ideas.jsonl`, the dataset a learned scorer will need.

## Files

| File | Role |
|---|---|
| `SKILL.md` | The method (frame, board, phases and checkpoints, verdict). |
| `debate.py` | Referee CLI: `run`, `apply`, `summary`, `close` (stdlib only). |
| `similarity.py` | Embeddings client, cosine, diversity, heuristic score. |
| `prompts/turn.md` | The prompt of one debate turn. |
| `test_debate.py` | Offline tests (fake LLM and embeddings): `python3 test_debate.py`. |

## Services

- LLM: OpenAI-compatible, `$LOCAL_LLM_URL`, else `127.0.0.1:8000`, else the Windows host seen from WSL. `reasoning_effort` is `xhigh`, `medium` or `low` (the chat template rejects `high`).
- Persona A (the strong model): per-persona `url`, `model`, `api_key_env` in the board for any OpenAI-compatible API (the key stays in the environment), or `"model": "self"` and the supervising agent plays the seat with `apply --as A`. A persona without `url` is the local LLM.
- Embeddings: OpenAI-compatible `/v1/embeddings`, `$SPARRING_EMBED_URL`, else `127.0.0.1:8002` (harrier-oss-v1-270m served by llama.cpp). If it is down, the duplicate check is off with a warning.

## How it was checked

- Offline tests cover the turn schedule, parsing, validation (missing check, length, role, own idea, unknown id, move limit), duplicate rejection, merge, stall detection, supervisor moves and the dataset export.
- Duplicate threshold: 12 hand-labelled pairs of ideas (6 rewordings, 6 related but different ideas). With harrier and an instruction prefix, rewordings score 0.81 to 0.93 and related ideas 0.74 to 0.83; the threshold 0.86 catches 4 of 6 rewordings and rejects no related idea. Without the prefix the two sets overlap (0.62 to 0.76 vs 0.58 to 0.71); paraphrase-multilingual-MiniLM overlaps more. The sample is small: re-calibrate on real boards.
- First two-model session (fictional topic: resetting a Postgres test database, checks run on a real Postgres 16): every idea of one domain sits at ~0.80 similarity, so the fixed 0.86 rejected variants of ideas and a synthesis (MERGE at 0.89). The threshold is now the larger of 0.86 and the board's mean similarity plus 0.08 (0.877 on that board: it lets the two variants through and still rejects the near-copy), and a MERGE is not duplicate-checked. The diversity warning now fires on a fall from the board's first measure, not on an absolute value.
