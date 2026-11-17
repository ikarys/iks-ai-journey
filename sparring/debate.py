#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import similarity

MAX_WORDS = 40
MAX_VERIFY_WORDS = 60
# An attack needs room for the failure mechanism and the check that confirms it (measured: 36-79 words).
MAX_ATTACK_WORDS = 70
MAX_OPS = 3
DEFAULT_SIM = 0.86

_endpoint: str | None = None


class LLMUnreachable(Exception):
    pass


def candidates():
    if os.environ.get("LOCAL_LLM_URL"):
        yield os.environ["LOCAL_LLM_URL"].rstrip("/")
    yield "http://127.0.0.1:8000"
    try:
        routes = subprocess.run(["ip", "route"], capture_output=True, text=True).stdout
        for ip in re.findall(r"^default via (\S+)", routes, re.M):
            yield f"http://{ip}:8000"
    except OSError:
        pass


def get_json(url: str, body: object | None = None, timeout: int = 5, headers: dict | None = None):
    data = json.dumps(body).encode() if body is not None else None
    hdrs = {"Content-Type": "application/json"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data, hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def call_llm(prompt: str, effort: str, persona_cfg: dict | None = None) -> str:
    if persona_cfg is None:
        persona_cfg = {}
    if persona_cfg.get("url"):
        url = persona_cfg["url"]
        model = persona_cfg.get("model")
        if not model:
            raise ValueError(f"persona with url={url} requires a 'model' field")
        api_key_env = persona_cfg.get("api_key_env")
        headers: dict[str, str] = {}
        if api_key_env:
            token = os.environ.get(api_key_env, "")
            if not token:
                raise LLMUnreachable(f"env {api_key_env} is empty")
            headers["Authorization"] = f"Bearer {token}"
        body: dict = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": persona_cfg.get("max_tokens", 8000),
        }
        if persona_cfg.get("effort"):
            body["reasoning_effort"] = persona_cfg["effort"]
        data = get_json(url + "/v1/chat/completions", body=body, timeout=1800, headers=headers)
        choices = data.get("choices") or []
        if not choices:
            return ""
        content = (choices[0].get("message") or {}).get("content") or ""
        return str(content).strip()
    else:
        global _endpoint
        if _endpoint is None:
            for base in candidates():
                try:
                    get_json(base + "/v1/models", timeout=5)
                    _endpoint = base
                    break
                except Exception:
                    continue
            if _endpoint is None:
                raise LLMUnreachable("no LLM endpoint")

        try:
            models = get_json(_endpoint + "/v1/models", timeout=5)
            model = models["data"][0]["id"]
        except Exception:
            model = ""

        body = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 32000,
            "reasoning_effort": effort,
        }
        data = get_json(_endpoint + "/v1/chat/completions", body=body, timeout=1800)
        choices = data.get("choices") or []
        if not choices:
            return ""
        content = (choices[0].get("message") or {}).get("content") or ""
        return str(content).strip()


def load_board(path: str | Path) -> dict:
    p = Path(path)
    board = json.loads(p.read_text(encoding="utf-8"))
    board.setdefault("goal", "")
    board.setdefault("axis", "")
    board.setdefault("constraints", "")
    board.setdefault("context", "")
    board.setdefault("personas", [])
    board.setdefault("ideas", [])
    board.setdefault("turn", 0)
    board.setdefault("next_id", 1)
    board.setdefault("vectors", {})
    board.setdefault("angle_notes", [])
    return board


def save_board(board: dict, path: str | Path) -> None:
    p = Path(path)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(board, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


def append_log(board_path: str | Path, lines: list[str]) -> None:
    log_path = Path(board_path).with_name("debate.log")
    with log_path.open("a", encoding="utf-8") as f:
        for line in lines:
            f.write(line + "\n")


def trunc(text: object, limit: int) -> str:
    s = str(text)
    if len(s) <= limit:
        return s
    if limit <= 3:
        return s[:limit]
    return s[: limit - 3] + "..."


def word_count(text: str) -> int:
    return len(text.split())


def is_str(value: object) -> bool:
    return isinstance(value, str)


def check_text(value: object, field: str, limit: int, non_empty: bool = False) -> str | None:
    if not is_str(value):
        return f"{field} missing"
    if non_empty and not value.strip():
        return f"{field} empty"
    if word_count(value) > limit:
        return f"{field} too long"
    return None


def schedule(turn: int) -> tuple[str, str]:
    persona = ["A", "B", "B", "A"][turn % 4]
    role = "proposer" if turn % 2 == 0 else "critic"
    return persona, role


def parse_moves(text: str) -> list[dict]:
    if not text:
        return []
    blocks = re.findall(r"```json\s*(.*?)```", text, re.S | re.I)
    candidate = blocks[-1] if blocks else text
    try:
        data = json.loads(candidate)
    except json.JSONDecodeError:
        return []
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list):
        return []
    return [item for item in data if isinstance(item, dict)]


def idea_by_id(board: dict, idea_id: str) -> dict | None:
    for idea in board.get("ideas", []):
        if idea.get("id") == idea_id:
            return idea
    return None


def new_id(board: dict) -> str:
    idea_id = f"I{board['next_id']}"
    board["next_id"] += 1
    return idea_id


def vector_candidates(board: dict, exclude_ids: frozenset[str] = frozenset()) -> list[tuple[str, list[float]]]:
    out: list[tuple[str, list[float]]] = []
    vectors = board.get("vectors", {})
    for idea in board.get("ideas", []):
        idea_id = idea.get("id", "")
        if idea_id in exclude_ids:
            continue
        vec = vectors.get(idea_id)
        if vec is not None:
            out.append((idea_id, vec))
    return out


_warned: set[str] = set()


def warn_once(msg: str) -> None:
    if msg not in _warned:
        _warned.add(msg)
        print(msg, file=sys.stderr)


DUP_MARGIN = 0.08  # ponytail: margin from one session (homogeneous board at 0.80 mean similarity); recalibrate on real boards


def dup_threshold(board: dict, sim: float) -> float:
    """On a single-domain board every pair looks alike to the embedder: require clearly more than the usual similarity."""
    vecs = [v for _, v in vector_candidates(board)]
    return max(sim, 1.0 - similarity.diversity(vecs) + DUP_MARGIN) if len(vecs) >= 3 else sim


def compute_embedding_and_novelty(
    board: dict,
    text: str,
    exclude_ids: frozenset[str] = frozenset(),
) -> tuple[list[float], float, tuple[str, float] | None]:
    try:
        vec = similarity.embed([text])[0]
    except OSError as e:
        warn_once(f"warning: embeddings unreachable ({e}), duplicate check off")
        return [], 1.0, None
    candidates = vector_candidates(board, exclude_ids)
    if not candidates:
        return vec, 1.0, None
    best, idx = similarity.max_similarity(vec, [c[1] for c in candidates])
    dup = (candidates[idx][0], best) if idx is not None else None
    novelty = 1.0 - best
    novelty = max(0.0, min(1.0, novelty))
    return vec, novelty, dup


def normalize_breaks(move: dict) -> None:
    # Models often send [] or omit the field when nothing is broken.
    value = move.get("breaks")
    if isinstance(value, list):
        value = ", ".join(str(v) for v in value)
    move["breaks"] = value if is_str(value) and value.strip() else "none"


def validate_op_fields(op: str, move: dict) -> str | None:
    if op in {"ADD", "MERGE"}:
        normalize_breaks(move)
    if op == "ADD":
        for field, limit in (("title", MAX_WORDS), ("gain", MAX_WORDS), ("verify", MAX_VERIFY_WORDS), ("breaks", MAX_WORDS)):
            err = check_text(move.get(field), field, limit, non_empty=(field == "verify"))
            if err:
                return err
        return None
    if op == "ATTACK":
        return check_text(move.get("text"), "text", MAX_ATTACK_WORDS, non_empty=True)
    if op == "REFINE":
        err = check_text(move.get("answer"), "answer", MAX_WORDS, non_empty=True)
        if err:
            return err
        for field, limit in (("title", MAX_WORDS), ("gain", MAX_WORDS), ("verify", MAX_VERIFY_WORDS)):
            if field in move and move[field] is not None:
                err = check_text(move.get(field), field, limit)
                if err:
                    return err
        return None
    if op == "MERGE":
        ids = move.get("ids")
        if not isinstance(ids, list) or not ids or not all(is_str(x) for x in ids):
            return "ids missing"
        for field, limit in (("title", MAX_WORDS), ("gain", MAX_WORDS), ("verify", MAX_VERIFY_WORDS), ("breaks", MAX_WORDS)):
            err = check_text(move.get(field), field, limit, non_empty=(field == "verify"))
            if err:
                return err
        return None
    if op == "DROP":
        return check_text(move.get("reason"), "reason", MAX_WORDS, non_empty=True)
    if op in {"VERIFIED", "FAILED"}:
        return check_text(move.get("result"), "result", MAX_WORDS, non_empty=True)
    if op == "ANGLE":
        return check_text(move.get("text"), "text", MAX_WORDS, non_empty=True)
    return None


def apply_move(
    board: dict,
    move: dict,
    persona: str,
    role: str,
    turn: int,
    is_supervisor: bool = False,
    sim: float = DEFAULT_SIM,
    author: str | None = None,
) -> tuple[bool, str, str]:
    if not is_supervisor:
        author = persona
    else:
        author = author or "claude"

    op = move.get("op")
    if not is_str(op):
        return False, "missing op", ""
    if op not in {"ADD", "ATTACK", "REFINE", "MERGE", "DROP", "VERIFIED", "FAILED", "ANGLE"}:
        return False, f"{op} unknown op", ""

    if is_supervisor:
        if op not in {"ADD", "ATTACK", "DROP", "VERIFIED", "FAILED", "ANGLE"}:
            return False, f"{op} not allowed in apply", ""
    elif role == "proposer":
        if op not in {"ADD", "REFINE", "MERGE"}:
            return False, f"{op} not allowed for proposer", ""
    elif role == "critic":
        if op not in {"ATTACK", "DROP"}:
            return False, f"{op} not allowed for critic", ""

    err = validate_op_fields(op, move)
    if err:
        return False, f"{op} {err}", ""

    if op == "ADD":
        vec, novelty, dup = compute_embedding_and_novelty(board, f"{move['title']}. {move['gain']}")
        if dup and dup[1] >= dup_threshold(board, sim):
            return False, f"ADD duplicate of {dup[0]} ({dup[1]:.2f}): to improve it, MERGE it with your change", ""
        idea_id = new_id(board)
        board["ideas"].append(
            {
                "id": idea_id,
                "title": move["title"],
                "gain": move["gain"],
                "verify": move["verify"],
                "breaks": move["breaks"],
                "status": "open",
                "attacks": [],
                "reason": "",
                "author": author,
                "turn": turn,
                "novelty": novelty,
                "score": similarity.heuristic_score({"title": move["title"], "gain": move["gain"], "verify": move["verify"]}),
                "result": "",
            }
        )
        board["vectors"][idea_id] = vec
        return True, "", f"ADD {idea_id}: {trunc(move['title'], 90)}"

    if op == "ATTACK":
        idea_id = move["id"]
        idea = idea_by_id(board, idea_id)
        if idea is None:
            return False, f"ATTACK {idea_id} unknown id", ""
        if not is_supervisor:
            if idea.get("author") == persona:
                return False, f"ATTACK {idea_id} own idea", ""
            if idea.get("status") == "dropped":
                return False, f"ATTACK {idea_id} dropped", ""
        idea.setdefault("attacks", []).append({"by": persona, "text": move["text"], "turn": turn})
        idea["status"] = "attacked"
        return True, "", f"ATTACK {idea_id}: {trunc(move['text'], 90)}"

    if op == "REFINE":
        idea_id = move["id"]
        idea = idea_by_id(board, idea_id)
        if idea is None:
            return False, f"REFINE {idea_id} unknown id", ""
        if not is_supervisor:
            if idea.get("author") != persona:
                return False, f"REFINE {idea_id} not own idea", ""
            if idea.get("status") != "attacked":
                return False, f"REFINE {idea_id} not attacked", ""
        idea.setdefault("attacks", []).append({"by": persona, "text": "REPLY: " + move["answer"], "turn": turn})
        idea["status"] = "open"
        changed_text = False
        for field in ("title", "gain", "verify"):
            if field in move and move[field] is not None:
                idea[field] = move[field]
                if field in {"title", "gain"}:
                    changed_text = True
        if changed_text:
            vec, novelty, _ = compute_embedding_and_novelty(board, f"{idea['title']}. {idea['gain']}", exclude_ids=frozenset({idea_id}))
            board["vectors"][idea_id] = vec
            idea["novelty"] = novelty
        idea["score"] = similarity.heuristic_score(idea)
        return True, "", f"REFINE {idea_id}: {trunc(move['answer'], 90)}"

    if op == "MERGE":
        source_ids = move["ids"]
        for source_id in source_ids:
            idea = idea_by_id(board, source_id)
            if idea is None:
                return False, f"MERGE {source_id} unknown id", ""
            if idea.get("status") == "dropped":
                return False, f"MERGE {source_id} dropped", ""
        vec, novelty, dup = compute_embedding_and_novelty(
            board,
            f"{move['title']}. {move['gain']}",
            exclude_ids=frozenset(source_ids),
        )
        idea_id = new_id(board)
        board["ideas"].append(
            {
                "id": idea_id,
                "title": move["title"],
                "gain": move["gain"],
                "verify": move["verify"],
                "breaks": move["breaks"],
                "status": "open",
                "attacks": [],
                "reason": "",
                "author": author,
                "turn": turn,
                "novelty": novelty,
                "score": similarity.heuristic_score({"title": move["title"], "gain": move["gain"], "verify": move["verify"]}),
                "result": "",
            }
        )
        board["vectors"][idea_id] = vec
        for source_id in source_ids:
            idea = idea_by_id(board, source_id)
            if idea is not None:
                idea["status"] = "dropped"
                idea["reason"] = f"merged into {idea_id}"
        return True, "", f"MERGE {idea_id} from {','.join(source_ids)}: {trunc(move['title'], 90)}"

    if op == "DROP":
        idea_id = move["id"]
        idea = idea_by_id(board, idea_id)
        if idea is None:
            return False, f"DROP {idea_id} unknown id", ""
        if not is_supervisor:
            if idea.get("author") == persona:
                return False, f"DROP {idea_id} own idea", ""
            if idea.get("status") not in {"open", "attacked"}:
                return False, f"DROP {idea_id} not droppable", ""
        idea["status"] = "dropped"
        idea["reason"] = move["reason"]
        return True, "", f"DROP {idea_id}: {trunc(move['reason'], 90)}"

    if op == "VERIFIED":
        idea_id = move["id"]
        idea = idea_by_id(board, idea_id)
        if idea is None:
            return False, f"VERIFIED {idea_id} unknown id", ""
        idea["status"] = "verified"
        idea["result"] = move["result"]
        return True, "", f"VERIFIED {idea_id}: {trunc(move['result'], 90)}"

    if op == "FAILED":
        idea_id = move["id"]
        idea = idea_by_id(board, idea_id)
        if idea is None:
            return False, f"FAILED {idea_id} unknown id", ""
        idea["status"] = "dropped"
        idea["reason"] = "check failed: " + move["result"]
        idea["result"] = move["result"]
        return True, "", f"FAILED {idea_id}: {trunc(move['result'], 90)}"

    if op == "ANGLE":
        board.setdefault("angle_notes", []).append(move["text"])
        return True, "", f"ANGLE: {trunc(move['text'], 90)}"

    return False, f"{op} unknown op", ""


def apply_moves(
    board: dict,
    moves: list[dict],
    persona: str,
    role: str,
    turn: int,
    is_supervisor: bool = False,
    sim: float = DEFAULT_SIM,
    author: str | None = None,
    limit: int | None = MAX_OPS,
) -> tuple[list[str], list[str]]:
    applied: list[str] = []
    rejected: list[str] = []
    for i, move in enumerate(moves):
        if limit is not None and i >= limit:
            op = move.get("op", "?") if isinstance(move, dict) else "?"
            rejected.append(f"{op} too many ops")
            continue
        ok, reason, detail = apply_move(
            board,
            move,
            persona=persona,
            role=role,
            turn=turn,
            is_supervisor=is_supervisor,
            sim=sim,
            author=author,
        )
        if ok:
            applied.append(detail)
        else:
            rejected.append(reason)
    if "diversity_start" not in board:
        vecs = [v for _, v in vector_candidates(board) if v]
        if len(vecs) >= 3:
            board["diversity_start"] = similarity.diversity(vecs)
    return applied, rejected


def render_board(board: dict) -> str:
    lines: list[str] = []
    for idea in board.get("ideas", []):
        if idea.get("status") == "dropped":
            continue
        lines.append(
            f"[{idea.get('id')} {idea.get('status')} by {idea.get('author', '?')}] "
            f"{idea.get('title', '')} — {idea.get('gain', '')} | "
            f"verify: {idea.get('verify', '')} | breaks: {idea.get('breaks', '')}"
            + (f" | check result: {idea['result']}" if idea.get("result") else "")
        )
        for attack in idea.get("attacks", []):
            lines.append(f"  - {attack.get('by', '?')}: {attack.get('text', '')}")
    for idea in board.get("ideas", []):
        if idea.get("status") != "dropped":
            continue
        lines.append(f"[{idea.get('id')} dropped] {idea.get('title', '')} — {idea.get('reason', '')}")
    return "\n".join(lines)


def render_angle_notes(board: dict) -> str:
    notes = board.get("angle_notes", [])
    if not notes:
        return "none"
    return "\n".join(f"- {note}" for note in notes)


ROLE_RULES = {
    "proposer": (
        "Allowed moves (all values are strings except ids):\n"
        '- {"op":"ADD","title":"...","gain":"what improves and by which mechanism","verify":"one runnable check","breaks":"constraint broken, or none"}\n'
        '- {"op":"REFINE","id":"I3","answer":"reply to the attack","gain":"optional new gain","verify":"optional","title":"optional"} '
        "(only YOUR OWN ideas that are attacked)\n"
        '- {"op":"MERGE","ids":["I1","I4"],"title":"...","gain":"...","verify":"...","breaks":"..."} '
        "(any live ideas, the partner's included; one id is fine: it is how you improve the partner's idea)\n"
        "A proposer never attacks or drops."
    ),
    "critic": (
        "Allowed moves (only on the partner's ideas, verified ones included: a check proves one claim, not the whole idea):\n"
        '- {"op":"ATTACK","id":"I3","text":"failure mechanism and the check that would confirm it"}\n'
        '- {"op":"DROP","id":"I3","reason":"why it cannot reach the goal"}\n'
        "A critic never adds, refines or touches its own ideas."
    ),
}
OPENING_HINT = "You have no idea on the board yet: open with up to {n} distinct ideas, far apart from each other."


def build_prompt(board: dict, persona: str, role: str) -> str:
    template = (Path(__file__).resolve().parent / "prompts" / "turn.md").read_text(encoding="utf-8")
    rules = ROLE_RULES[role]
    if role == "proposer" and not any(i["author"] == persona for i in board.get("ideas", [])):
        rules += "\n" + OPENING_HINT.format(n=MAX_OPS)
    live = [i for i in board.get("ideas", []) if i.get("status") != "dropped"]
    mine = ", ".join(i["id"] for i in live if i.get("author") == persona) or "none"
    theirs = ", ".join(i["id"] for i in live if i.get("author") != persona) or "none"
    rules += f"\nYour ideas: {mine}. Ideas you may target as critic: {theirs}."
    angle = persona_config(board, persona).get("angle", "")
    rejected_list = board.get("last_rejected", {}).get(f"{persona}/{role}", [])
    rejected_text = "none" if not rejected_list else "\n".join(f"- {r}" for r in rejected_list)
    return (
        template
        .replace("{{GOAL}}", board.get("goal", ""))
        .replace("{{AXIS}}", board.get("axis", ""))
        .replace("{{CONSTRAINTS}}", board.get("constraints", ""))
        .replace("{{CONTEXT}}", board.get("context", ""))
        .replace("{{PERSONA}}", persona)
        .replace("{{ANGLE}}", angle)
        .replace("{{ROLE}}", role)
        .replace("{{ROLE_RULES}}", rules)
        .replace("{{MAX_OPS}}", str(MAX_OPS))
        .replace("{{BOARD}}", render_board(board))
        .replace("{{ANGLE_NOTES}}", render_angle_notes(board))
        .replace("{{REJECTED}}", rejected_text)
    )


def persona_config(board: dict, persona: str) -> dict:
    return next((p for p in board.get("personas", []) if p.get("name") == persona), {})


def has_targets(board: dict, persona: str) -> bool:
    return any(i["author"] != persona and i["status"] in {"open", "attacked"} for i in board.get("ideas", []))


def finish_turn(
    board: dict,
    board_path: str | Path,
    persona: str,
    role: str,
    turn: int,
    applied: list[str],
    rejected: list[str],
    reply: str = "",
) -> None:
    prefix = f"T{turn} {persona}/{role}"
    out_lines = [f"{prefix} {line}" for line in applied]
    if rejected:
        out_lines.append(f"{prefix} rejected {len(rejected)}: " + "; ".join(rejected))
    for line in out_lines:
        print(line)
    log_lines = [f"===== T{turn} {persona} {role} ====="]
    if reply:
        log_lines.append(reply)
    log_lines.extend(out_lines)
    log_lines.append("")
    append_log(board_path, log_lines)
    board["turn"] = turn + 1
    save_board(board, board_path)


def run_turn(board: dict, board_path: str | Path, effort: str, sim: float) -> int | None:
    """Play one turn; returns the number of applied moves, or None if the turn was skipped."""
    turn = int(board.get("turn", 0))
    persona, role = schedule(turn)
    if role == "critic" and not has_targets(board, persona):
        print(f"T{turn} {persona}/critic skipped: nothing to attack")
        board["turn"] = turn + 1
        save_board(board, board_path)
        return None
    prompt = build_prompt(board, persona, role)
    reply = call_llm(prompt, effort, persona_config(board, persona))
    moves = parse_moves(reply)
    applied, rejected = apply_moves(
        board,
        moves,
        persona=persona,
        role=role,
        turn=turn,
        is_supervisor=False,
        sim=sim,
        limit=MAX_OPS,
    )
    board.setdefault("last_rejected", {})[f"{persona}/{role}"] = rejected
    finish_turn(board, board_path, persona, role, turn, applied, rejected, reply)
    return len(applied)


def summary_lines(board: dict) -> list[str]:
    ideas = board.get("ideas", [])
    counts = {"open": 0, "attacked": 0, "verified": 0, "dropped": 0}
    live: list[dict] = []
    for idea in ideas:
        status = idea.get("status", "open")
        counts[status] = counts.get(status, 0) + 1
        if status != "dropped":
            live.append(idea)

    vectors = board.get("vectors", {})
    live_vecs = [vectors.get(idea.get("id", ""), []) for idea in live]
    diversity = similarity.diversity(live_vecs)

    lines = [
        f"ideas: {counts.get('open', 0)} open, {counts.get('attacked', 0)} attacked, "
        f"{counts.get('verified', 0)} verified, {counts.get('dropped', 0)} dropped | "
        f"diversity {diversity:.2f}"
    ]

    def fmt_idea(idea: dict, prefix: str = "") -> str:
        return (
            f"{prefix}{idea.get('id', '')} {idea.get('status', 'open'):<8} "
            f"s{float(idea.get('score', 0.0)):.2f} n{float(idea.get('novelty', 0.0)):.2f} "
            f"{idea.get('author', '?')}  {trunc(idea.get('title', ''), 70)}"
        )

    live_sorted = sorted(live, key=lambda i: (-float(i.get("score", 0.0)), i.get("id", "")))
    for idea in live_sorted:
        lines.append(fmt_idea(idea))

    if live_sorted:
        top3 = {idea.get("id", "") for idea in live_sorted[:3]}
        explore = sorted(live, key=lambda i: (-float(i.get("novelty", 0.0)), i.get("id", "")))[0]
        if explore.get("id", "") not in top3:
            lines.append(fmt_idea(explore, prefix="explore: "))

    start = board.get("diversity_start")
    if len(live) >= 3 and start and diversity < 0.75 * start:
        lines.append(f"warning: diversity fell from {start:.2f} to {diversity:.2f}, consider an ANGLE move")
    return lines


def print_summary(board: dict) -> None:
    for line in summary_lines(board):
        print(line)


def cmd_run(args: argparse.Namespace) -> None:
    board_path = Path(args.board)
    board = load_board(board_path)
    stop = None
    consecutive_zero = 0

    for _ in range(int(args.turns)):
        turn = int(board.get("turn", 0))
        if turn >= int(args.budget):
            stop = "budget"
            break
        persona, role = schedule(turn)
        if persona_config(board, persona).get("model") == "self":
            if role == "critic" and not has_targets(board, persona):
                print(f"T{turn} {persona}/critic skipped: nothing to attack")
                board["turn"] = turn + 1
                save_board(board, board_path)
                continue
            else:
                print(f"T{turn} {persona}/{role}: your turn — debate.py apply BOARD MOVES --as {persona}")
                print_summary(board)
                print("stop: self-turn")
                return
        applied = run_turn(board, board_path, args.effort, float(args.sim))
        if applied is None:
            continue
        if applied == 0:
            consecutive_zero += 1
        else:
            consecutive_zero = 0
        if consecutive_zero >= 2:
            stop = "stalled"
            break
        if int(board.get("turn", 0)) >= int(args.budget):
            stop = "budget"
            break

    if stop is None:
        stop = "turns"
    print_summary(board)
    print(f"stop: {stop}")


def cmd_apply(args: argparse.Namespace) -> None:
    board_path = Path(args.board)
    board = load_board(board_path)
    if args.moves_file == "-":
        moves = json.load(sys.stdin)
    else:
        moves = json.loads(Path(args.moves_file).read_text(encoding="utf-8"))
    if isinstance(moves, dict):
        moves = [moves]
    if not isinstance(moves, list):
        moves = []

    turn = int(board.get("turn", 0))
    persona_names = {p.get("name") for p in board.get("personas", [])}
    if args.as_ in persona_names:
        persona, role = schedule(turn)
        if args.as_ != persona:
            print(f"error: it is {persona}'s turn (T{turn})")
            raise SystemExit(2)
        applied, rejected = apply_moves(
            board,
            moves,
            persona=args.as_,
            role=role,
            turn=turn,
            is_supervisor=False,
            sim=float(args.sim),
            author=args.as_,
            limit=MAX_OPS,
        )
        board.setdefault("last_rejected", {})[f"{args.as_}/{role}"] = rejected
        finish_turn(board, board_path, args.as_, role, turn, applied, rejected)
        print_summary(board)
    else:
        applied, rejected = apply_moves(
            board,
            moves,
            persona=args.as_,
            role="supervisor",
            turn=turn,
            is_supervisor=True,
            sim=float(args.sim),
            author=args.as_,
            limit=None,
        )
        out_lines = [f"S {line}" for line in applied]
        if rejected:
            out_lines.append(f"S rejected {len(rejected)}: " + "; ".join(rejected))
        for line in out_lines:
            print(line)
        append_log(board_path, [f"===== S {args.as_} =====", *out_lines, ""])
        save_board(board, board_path)
        print_summary(board)


def cmd_summary(args: argparse.Namespace) -> None:
    board = load_board(args.board)
    print_summary(board)


def cmd_close(args: argparse.Namespace) -> None:
    board = load_board(args.board)
    chosen = {x.strip() for x in str(args.chosen).split(",") if x.strip()} if args.chosen else set()
    dataset = Path(args.dataset).expanduser() if args.dataset else Path.home() / ".local" / "share" / "sparring" / "ideas.jsonl"
    dataset.parent.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).isoformat()
    n = 0
    with dataset.open("a", encoding="utf-8") as f:
        for idea in board.get("ideas", []):
            line = {
                "ts": ts,
                "goal": board.get("goal", ""),
                "axis": board.get("axis", ""),
                "id": idea.get("id", ""),
                "title": idea.get("title", ""),
                "gain": idea.get("gain", ""),
                "verify": idea.get("verify", ""),
                "breaks": idea.get("breaks", ""),
                "status": idea.get("status", ""),
                "n_attacks": len(idea.get("attacks", [])),
                "author": idea.get("author", ""),
                "novelty": idea.get("novelty", 0.0),
                "score": idea.get("score", 0.0),
                "result": idea.get("result", ""),
                "chosen": idea.get("id", "") in chosen,
            }
            f.write(json.dumps(line, ensure_ascii=False) + "\n")
            n += 1
    print(f"{n} ideas appended to {dataset}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Deterministic debate referee")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_run = sub.add_parser("run")
    p_run.add_argument("board")
    p_run.add_argument("--turns", type=int, default=4)
    p_run.add_argument("--effort", default="medium", choices=["xhigh", "medium", "low"])
    p_run.add_argument("--sim", type=float, default=DEFAULT_SIM)
    p_run.add_argument("--budget", type=int, default=16)
    p_run.set_defaults(func=cmd_run)

    p_apply = sub.add_parser("apply")
    p_apply.add_argument("board")
    p_apply.add_argument("moves_file")
    p_apply.add_argument("--as", dest="as_", default="claude")
    p_apply.add_argument("--sim", type=float, default=DEFAULT_SIM)
    p_apply.set_defaults(func=cmd_apply)

    p_summary = sub.add_parser("summary")
    p_summary.add_argument("board")
    p_summary.set_defaults(func=cmd_summary)

    p_close = sub.add_parser("close")
    p_close.add_argument("board")
    p_close.add_argument("--chosen", default="")
    p_close.add_argument("--dataset", default="")
    p_close.set_defaults(func=cmd_close)

    args = parser.parse_args(argv)
    try:
        args.func(args)
    except LLMUnreachable as exc:
        print(f"LLM unreachable: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
