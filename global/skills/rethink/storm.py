"""Storm brainstorming pipeline."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any, Iterable

import similarity

# --- shared helpers (LLM client, board IO, move parsing, duplicate threshold) ---

MAX_WORDS = 40

MAX_VERIFY_WORDS = 60

MAX_ATTACK_WORDS = 70

DEFAULT_SIM = 0.86

_endpoint: str | None = None
_warned: set[str] = set()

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

def warn_once(msg: str) -> None:
    if msg not in _warned:
        _warned.add(msg)
        print(msg, file=sys.stderr)

DUP_MARGIN = 0.08  # ponytail: margin from one session (homogeneous board at 0.80 mean similarity); recalibrate on real boards

def dup_threshold(board: dict, sim: float) -> float:
    """On a single-domain board every pair looks alike to the embedder: require clearly more than the usual similarity."""
    vecs = [v for _, v in vector_candidates(board)]
    return max(sim, 1.0 - similarity.diversity(vecs) + DUP_MARGIN) if len(vecs) >= 3 else sim

def persona_config(board: dict, persona: str) -> dict:
    return next((p for p in board.get("personas", []) if p.get("name") == persona), {})


# --- storm pipeline ---

LLM_PHASES = ("diverge", "extend", "attack", "reply", "weigh", "rescore")
PERSONA_OPS = {
    "diverge": {"ADD"},
    "extend": {"EXTEND"},
    "attack": {"ATTACK"},
    "reply": {"REPLY"},
    "weigh": {"SCORE"},
    "rescore": {"RESCORE"},
    "group": set(),
    "check": set(),
    "report": set(),
}
SUPERVISOR_OPS = {"VERIFIED", "FAILED", "DROP", "ADD"}
PRE_WEIGH_PHASES = {"diverge", "extend", "group", "attack", "reply", "check"}

PROMPT_DIR = Path(__file__).resolve().parent / "prompts"


def _id_num(idea_id: str) -> int:
    try:
        return int(str(idea_id).lstrip("Ii"))
    except ValueError:
        return 0


def _warn_embed_off() -> None:
    try:
        warn_once("storm-embed-off")
    except TypeError:
        try:
            warn_once("storm-embed-off", "embeddings off; duplicate checks disabled")
        except Exception:
            pass
    except Exception:
        pass


def _load_board(path: str) -> dict[str, Any]:
    board = load_board(path)
    board.setdefault("phase", "diverge")
    board.setdefault("n", 4)
    board.setdefault("done", {})
    board.setdefault("ideas", [])
    board.setdefault("vectors", {})
    board.setdefault("disputed", [])
    for idea in board["ideas"]:  # boards written before status "failed" existed
        last = _last_check(idea)
        if idea.get("status") == "live" and last is not None and not last.get("ok"):
            idea["status"] = "failed"
            idea.setdefault("fail_reason", last.get("result", ""))
    return board


def _save_board(board: dict[str, Any], path: str) -> None:
    save_board(board, path)


def _append_log(board_path: str, text: str) -> None:
    log_path = os.path.join(os.path.dirname(os.path.abspath(board_path)), "storm.log")
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(text.rstrip("\n") + "\n")


def _text(value: Any, field: str, limit: int, non_empty: bool = False) -> tuple[str | None, str | None]:
    if value is None:
        if non_empty:
            return None, f"{field} missing"
        return "", None
    if not isinstance(value, str):
        return None, f"{field} missing"
    val = value.strip()
    if non_empty and not val:
        return None, f"{field} missing"
    if len(val.split()) > limit:
        return None, f"{field} too long"
    try:
        checked = check_text(val, field, limit, non_empty=non_empty)
        if isinstance(checked, str):
            val = checked.strip()
    except Exception:
        pass
    if non_empty and not val:
        return None, f"{field} missing"
    if len(val.split()) > limit:
        return None, f"{field} too long"
    return val, None


def _int(value: Any, field: str, lo: int = 1, hi: int = 5) -> tuple[int | None, str | None]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None, f"{field} must be an int"
    if value < lo or value > hi:
        return None, f"{field} out of range"
    return value, None


def _idea_id(value: Any) -> tuple[str | None, str | None]:
    if not isinstance(value, str) or not value.strip():
        return None, "missing id"
    return value.strip(), None


def _idea_text(idea: dict[str, Any]) -> str:
    return f"{idea.get('title', '')}. {idea.get('gain', '')}"


def _live_candidates(
    board: dict[str, Any],
    exclude_ids: Iterable[str],
    author: str | None = None,
    parent: str | None = None,
) -> list[tuple[str, list[float]]]:
    exclude = set(exclude_ids)
    out: list[tuple[str, list[float]]] = []
    vectors = board.get("vectors", {})
    for idea in board.get("ideas", []):
        idea_id = idea.get("id")
        if not idea_id or idea_id in exclude:
            continue
        if idea.get("status") != "live":
            continue
        if author is not None and idea.get("author") != author:
            continue
        if parent is not None and idea.get("parent") != parent:
            continue
        vec = vectors.get(idea_id)
        if vec:
            out.append((idea_id, vec))
    return out


def _embed_duplicate(
    text: str,
    candidates: list[tuple[str, list[float]]],
    threshold: float,
) -> tuple[list[float] | None, tuple[str, float] | None]:
    texts = [text] + [_idea_text(idea_by_id(board, cid)) if (board := None) is None else "" for cid in []]
    return None, None


def _total(score: dict[str, Any] | None) -> int | None:
    if not score:
        return None
    try:
        return int(score["gain"]) + int(score["reversibility"]) + (6 - int(score["risk"])) + (6 - int(score["cost"]))
    except Exception:
        return None


def _mean_total(idea: dict[str, Any]) -> float:
    scores = idea.get("scores", {})
    totals = [t for t in (_total(scores.get("A")), _total(scores.get("B"))) if t is not None]
    return sum(totals) / len(totals) if totals else 0.0


def _last_check(idea: dict[str, Any]) -> dict[str, Any] | None:
    checks = idea.get("checks", [])
    return checks[-1] if checks else None


def _author_label(idea: dict[str, Any]) -> str:
    author = idea.get("author", "?")
    parent = idea.get("parent")
    return f"{author}<-{parent}" if parent else str(author)


def render_board(board: dict[str, Any], persona: str, show_scores: bool = False) -> str:
    lines: list[str] = []
    live = [i for i in board.get("ideas", []) if i.get("status") == "live"]
    live.sort(key=lambda i: _id_num(i.get("id", "")))
    for idea in live:
        iid = idea.get("id", "?")
        label = f"[{_author_label(idea)}]"
        title = trunc(str(idea.get("title", "")), 80)
        gain = trunc(str(idea.get("gain", "")), 80)
        verify = trunc(str(idea.get("verify", "")), 80)
        breaks = trunc(str(idea.get("breaks", "none")), 80)
        lines.append(f"{iid} {label} {title} | gain: {gain} | verify: {verify} | breaks: {breaks}")
        extra: list[str] = []
        attacks = idea.get("attacks", [])
        if attacks:
            extra.append("attacks: " + " ; ".join(f"{a.get('by', '?')}: {trunc(str(a.get('text', '')), 80)}" for a in attacks))
        replies = idea.get("replies", [])
        if replies:
            reply = replies[0]
            reply_text = trunc(str(reply.get("text", "")), 80)
            reply_verify = trunc(str(reply.get("verify", "")), 60)
            if reply_verify:
                extra.append(f"reply: {reply_text} (verify: {reply_verify})")
            else:
                extra.append(f"reply: {reply_text}")
        check = _last_check(idea)
        if check:
            status = "ok" if check.get("ok") else "FAIL"
            extra.append(f"check: {status} {trunc(str(check.get('result', '')), 80)}")
        if show_scores:
            scores = idea.get("scores", {})
            parts = []
            for seat in ("A", "B"):
                sc = scores.get(seat)
                if not sc:
                    continue
                total = _total(sc)
                parts.append(
                    f"{seat} gain{sc.get('gain')} risk{sc.get('risk')} rev{sc.get('reversibility')} "
                    f"cost{sc.get('cost')} total{total} why {trunc(str(sc.get('why', '')), 80)}"
                )
            if parts:
                extra.append("scores: " + " ; ".join(parts))
        if extra:
            lines.append("   " + " ; ".join(extra))
    for idea in board.get("ideas", []):
        if idea.get("status") == "merged":
            merged_from = idea.get("merged_from", [])
            target = merged_from[0] if merged_from else "?"
            lines.append(f"merged: {idea.get('id', '?')} -> {target}")
        elif idea.get("status") == "dropped":
            reason = idea.get("drop_reason") or (_last_check(idea) or {}).get("result", "")
            lines.append(f"dropped: {idea.get('id', '?')} ({trunc(str(reason), 80)})")
        elif idea.get("status") == "failed":
            reason = idea.get("fail_reason") or (_last_check(idea) or {}).get("result", "")
            lines.append(f"failed: {idea.get('id', '?')} {trunc(str(reason), 60)}")
    return "\n".join(lines)


def _render_disputed(board: dict[str, Any], persona: str) -> str:
    disputed = set(board.get("disputed", []))
    filtered = {"ideas": [i for i in board.get("ideas", []) if i.get("id") in disputed]}
    return render_board(filtered, persona, show_scores=True)


def _load_prompt(name: str) -> str:
    return (PROMPT_DIR / name).read_text(encoding="utf-8")


def _move_grammar(phase: str, board: dict[str, Any]) -> str:
    if phase == "diverge":
        return f'up to {board.get("n", 4)} {{"op":"ADD","title","gain","verify","breaks"}}'
    if phase == "extend":
        return 'up to 2 {"op":"EXTEND","id","title","gain","verify","breaks"}'
    if phase == "attack":
        return 'up to 3 {"op":"ATTACK","id","text"}'
    if phase == "reply":
        return 'up to 3 {"op":"REPLY","id","answer","verify"} on your own attacked ideas'
    if phase == "weigh":
        return '{"op":"SCORE","id","gain","risk","reversibility","cost","why"} for every live idea'
    if phase == "rescore":
        return f'up to {len(board.get("disputed", []))} {{"op":"RESCORE","id","gain","risk","reversibility","cost","why"}}'
    return "[]"


def build_prompt(board: dict[str, Any], phase: str, persona: str) -> str:
    cfg = persona_config(board, persona)
    template = _load_prompt(f"storm_{phase}.md")
    if phase == "diverge":
        board_rendering = ""
    elif phase == "rescore":
        board_rendering = _render_disputed(board, persona)
    else:
        board_rendering = render_board(board, persona, show_scores=False)
    replacements = {
        "PERSONA": str(cfg.get("name", persona)),
        "ANGLE": str(cfg.get("angle", "")),
        "GOAL": str(board.get("goal", "")),
        "AXIS": str(board.get("axis", "")),
        "CONSTRAINTS": str(board.get("constraints", "")),
        "CONTEXT": str(board.get("context", "")),
        "BOARD": board_rendering,
        "N": str(board.get("n", 4)),
    }
    for token, value in replacements.items():
        template = template.replace("{{" + token + "}}", value)
    return template


def _print_self_step(board: dict[str, Any], phase: str, persona: str) -> None:
    """Print the board for a self-step. Ideas already shown to this persona are compacted to one
    line; their attacks/check line is repeated only when something new arrived."""
    print(f"stop: self-step {phase} {persona}")
    if phase == "rescore":
        print(_render_disputed(board, persona))
    elif phase != "diverge":
        seen: dict[str, int] = board.setdefault("seen", {}).setdefault(persona, {})
        for idea in sorted(board.get("ideas", []), key=lambda i: _id_num(i.get("id", ""))):
            iid, status = idea.get("id", "?"), idea.get("status")
            extras = len(idea.get("attacks", [])) + len(idea.get("checks", [])) + len(idea.get("replies", []))
            if iid not in seen:
                print(render_board({"ideas": [idea]}, persona, show_scores=False))
            elif status == "live":
                last = _last_check(idea)
                chk = "-" if last is None else ("ok" if last.get("ok") else "FAIL")
                title = trunc(str(idea.get("title", "")), 80)
                print(f"{iid} [{_author_label(idea)}] {title} | att {len(idea.get('attacks', []))} | chk {chk}")
                if extras > seen[iid]:
                    rendered = render_board({"ideas": [idea]}, persona, show_scores=False).splitlines()
                    if len(rendered) > 1:
                        print(rendered[1])
            seen[iid] = extras
    print(f"moves: {_move_grammar(phase, board)}")


def _add_idea(
    board: dict[str, Any],
    author: str,
    title: str,
    gain: str,
    verify: str,
    breaks: str,
    parent: str | None,
    vec: list[float] | None,
) -> dict[str, Any]:
    idea_id = new_id(board)
    idea = {
        "id": idea_id,
        "title": title,
        "gain": gain,
        "verify": verify,
        "breaks": breaks,
        "author": author,
        "parent": parent,
        "status": "live",
        "aka": [],
        "merged_from": [],
        "attacks": [],
        "checks": [],
        "scores": {},
    }
    board["ideas"].append(idea)
    if vec is not None:
        board.setdefault("vectors", {})[idea_id] = vec
    return idea


def _check_duplicate(
    board: dict[str, Any],
    text: str,
    candidates: list[tuple[str, list[float]]],
    threshold: float,
) -> tuple[list[float] | None, tuple[str, float] | None]:
    if not candidates:
        try:
            return similarity.embed([text])[0], None
        except OSError:
            _warn_embed_off()
            return None, None
    texts = [text]
    for cid, _ in candidates:
        idea = idea_by_id(board, cid)
        if idea:
            texts.append(_idea_text(idea))
    try:
        vecs = similarity.embed(texts)
    except OSError:
        _warn_embed_off()
        return None, None
    new_vec = vecs[0]
    if len(vecs) <= 1:
        return new_vec, None
    best, idx = similarity.max_similarity(new_vec, vecs[1:])
    if best >= threshold:
        return new_vec, (candidates[idx][0], float(best))
    return new_vec, None


def _validate_idea_fields(move: dict[str, Any]) -> tuple[dict[str, str] | None, str | None]:
    title, err = _text(move.get("title"), "title", MAX_WORDS, True)
    if err:
        return None, f"ADD: {err}"
    gain, err = _text(move.get("gain"), "gain", MAX_WORDS, True)
    if err:
        return None, f"ADD: {err}"
    verify, err = _text(move.get("verify"), "verify", MAX_VERIFY_WORDS, True)
    if err:
        return None, f"ADD: {err}"
    breaks, err = _text(move.get("breaks"), "breaks", MAX_WORDS, False)
    if err:
        return None, f"ADD: {err}"
    if breaks is None:
        breaks = ""
    if not breaks:
        breaks = "none"
    return {"title": title, "gain": gain, "verify": verify, "breaks": breaks}, None


def _validate_score_fields(move: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    gain, err = _int(move.get("gain"), "gain")
    if err:
        return None, f"SCORE: {err}"
    risk, err = _int(move.get("risk"), "risk")
    if err:
        return None, f"SCORE: {err}"
    reversibility, err = _int(move.get("reversibility"), "reversibility")
    if err:
        return None, f"SCORE: {err}"
    cost, err = _int(move.get("cost"), "cost")
    if err:
        return None, f"SCORE: {err}"
    why, err = _text(move.get("why") or "", "why", MAX_WORDS, False)
    if err:
        return None, f"SCORE: {err}"
    return {"gain": gain, "risk": risk, "reversibility": reversibility, "cost": cost, "why": why}, None


def apply_moves(board: dict[str, Any], phase: str, persona: str, moves: list[Any], sim: float) -> tuple[list[str], list[str]]:
    deltas: list[str] = []
    rejections: list[str] = []
    threshold = dup_threshold(board, sim)
    counts = {"ADD": 0, "EXTEND": 0, "ATTACK": 0, "REPLY": 0}
    scored_ids: list[str] = []
    label = "S" if persona == "claude" else persona
    allowed = SUPERVISOR_OPS if persona == "claude" else PERSONA_OPS.get(phase, set())

    for move in moves:
        if not isinstance(move, dict):
            rejections.append("move not an object")
            continue
        op = move.get("op")
        if op not in allowed:
            rejections.append(f"{op} not allowed in {phase}")
            continue

        if op == "ADD":
            if persona in ("A", "B"):
                if phase != "diverge":
                    rejections.append(f"ADD not allowed in {phase}")
                    continue
                if counts["ADD"] >= int(board.get("n", 4)):
                    rejections.append("ADD quota exceeded")
                    continue
            else:
                if phase not in PRE_WEIGH_PHASES:
                    rejections.append(f"ADD not allowed in {phase}")
                    continue
            fields, err = _validate_idea_fields(move)
            if err:
                rejections.append(err.replace("ADD:", f"{op}:", 1))
                continue
            if persona == "claude":
                candidates = _live_candidates(board, [])
            else:
                candidates = _live_candidates(board, [], author=persona)
            vec, dup = _check_duplicate(board, f"{fields['title']}. {fields['gain']}", candidates, threshold)
            if dup:
                rejections.append(f"ADD duplicate of {dup[0]} ({dup[1]:.2f})")
                continue
            author = "claude" if persona == "claude" else persona
            idea = _add_idea(board, author, fields["title"], fields["gain"], fields["verify"], fields["breaks"], None, vec)
            counts["ADD"] += 1
            prefix = f"{phase} {persona}" if persona in ("A", "B") else "S"
            deltas.append(f"{prefix}: ADD {idea['id']} {trunc(fields['title'], 80)}")

        elif op == "EXTEND":
            if phase != "extend":
                rejections.append(f"EXTEND not allowed in {phase}")
                continue
            if counts["EXTEND"] >= 2:
                rejections.append("EXTEND quota exceeded")
                continue
            iid, err = _idea_id(move.get("id"))
            if err:
                rejections.append(f"EXTEND: {err}")
                continue
            target = idea_by_id(board, iid)
            if not target:
                rejections.append(f"EXTEND {iid} unknown id")
                continue
            if target.get("status") != "live":
                rejections.append(f"EXTEND {iid} not live")
                continue
            if target.get("author") == persona:
                rejections.append(f"EXTEND {iid} not partner's idea")
                continue
            fields, err = _validate_idea_fields(move)
            if err:
                rejections.append(err.replace("ADD:", f"{op}:", 1))
                continue
            candidates = _live_candidates(board, [iid], parent=iid)
            vec, dup = _check_duplicate(board, f"{fields['title']}. {fields['gain']}", candidates, threshold)
            if dup:
                rejections.append(f"EXTEND duplicate of {dup[0]} ({dup[1]:.2f})")
                continue
            child = _add_idea(board, persona, fields["title"], fields["gain"], fields["verify"], fields["breaks"], iid, vec)
            counts["EXTEND"] += 1
            deltas.append(f"extend {persona}: EXTEND {child['id']} from {iid} {trunc(fields['title'], 80)}")

        elif op == "ATTACK":
            if phase != "attack":
                rejections.append(f"ATTACK not allowed in {phase}")
                continue
            if counts["ATTACK"] >= 3:
                rejections.append("ATTACK quota exceeded")
                continue
            iid, err = _idea_id(move.get("id"))
            if err:
                rejections.append(f"ATTACK: {err}")
                continue
            target = idea_by_id(board, iid)
            if not target:
                rejections.append(f"ATTACK {iid} unknown id")
                continue
            if target.get("status") != "live":
                rejections.append(f"ATTACK {iid} not live")
                continue
            if target.get("author") == persona:
                rejections.append(f"ATTACK {iid} not partner's idea")
                continue
            text, err = _text(move.get("text"), "text", MAX_ATTACK_WORDS, True)
            if err:
                rejections.append(f"ATTACK: {err}")
                continue
            target.setdefault("attacks", []).append({"by": persona, "text": text})
            counts["ATTACK"] += 1
            deltas.append(f"attack {persona}: ATTACK {iid} {trunc(text, 80)}")

        elif op == "REPLY":
            if phase != "reply":
                rejections.append(f"REPLY not allowed in {phase}")
                continue
            if counts["REPLY"] >= 3:
                rejections.append("REPLY quota exceeded")
                continue
            iid, err = _idea_id(move.get("id"))
            if err:
                rejections.append(f"REPLY: {err}")
                continue
            target = idea_by_id(board, iid)
            if not target:
                rejections.append(f"REPLY {iid} unknown id")
                continue
            if target.get("status") != "live":
                rejections.append(f"REPLY {iid} not live")
                continue
            if target.get("author") != persona:
                rejections.append(f"REPLY {iid} not your idea")
                continue
            if not target.get("attacks"):
                rejections.append(f"REPLY {iid} no attacks")
                continue
            if any(r.get("by") == persona for r in target.get("replies", [])):
                rejections.append(f"REPLY {iid} already answered")
                continue
            answer, err = _text(move.get("answer"), "answer", MAX_WORDS, True)
            if err:
                rejections.append(f"REPLY: {err}")
                continue
            verify, err = _text(move.get("verify"), "verify", MAX_VERIFY_WORDS, False)
            if err:
                rejections.append(f"REPLY: {err}")
                continue
            target.setdefault("replies", []).append({"by": persona, "text": answer, "verify": verify})
            counts["REPLY"] += 1
            deltas.append(f"reply {persona}: REPLY {iid} {trunc(answer, 80)}")

        elif op in {"VERIFIED", "FAILED", "DROP"}:
            iid, err = _idea_id(move.get("id"))
            if err:
                rejections.append(f"{op}: {err}")
                continue
            target = idea_by_id(board, iid)
            if not target:
                rejections.append(f"{op} {iid} unknown id")
                continue
            if op == "DROP":
                reason, err = _text(move.get("reason"), "reason", MAX_WORDS, True)
                if err:
                    rejections.append(f"DROP: {err}")
                    continue
                target["status"] = "dropped"
                target["drop_reason"] = reason
                deltas.append(f"check {label}: DROP {iid} {trunc(reason, 80)}")
                continue
            result, err = _text(move.get("result"), "result", MAX_VERIFY_WORDS, True)
            if err:
                rejections.append(f"{op}: {err}")
                continue
            if op == "VERIFIED":
                if target.get("status") == "failed":
                    target["status"] = "live"
                target.setdefault("checks", []).append({"by": label, "ok": True, "result": result})
            else:
                target["status"] = "failed"
                target["fail_reason"] = result
                target.setdefault("checks", []).append({"by": label, "ok": False, "result": result})
            deltas.append(f"check {label}: {op} {iid} {trunc(result, 80)}")

        elif op in {"SCORE", "RESCORE"}:
            if op == "SCORE" and phase != "weigh":
                rejections.append(f"SCORE not allowed in {phase}")
                continue
            if op == "RESCORE" and phase != "rescore":
                rejections.append(f"RESCORE not allowed in {phase}")
                continue
            iid, err = _idea_id(move.get("id"))
            if err:
                rejections.append(f"{op}: {err}")
                continue
            target = idea_by_id(board, iid)
            if not target:
                rejections.append(f"{op} {iid} unknown id")
                continue
            if target.get("status") == "failed":
                rejections.append(f"{op} {iid} failed")
                continue
            if target.get("status") != "live":
                rejections.append(f"{op} {iid} not live")
                continue
            if op == "RESCORE" and iid not in board.get("disputed", []):
                rejections.append(f"RESCORE {iid} not disputed")
                continue
            score, err = _validate_score_fields(move)
            if err:
                rejections.append(err.replace("SCORE:", f"{op}:", 1))
                continue
            old_total = _total(target.get("scores", {}).get(persona))
            target.setdefault("scores", {})[persona] = score
            if op == "SCORE":
                scored_ids.append(iid)
            else:
                new_total = _total(score)
                deltas.append(f"rescore {persona}: {iid} {old_total if old_total is not None else 0}->{new_total}")

    if persona in ("A", "B") and phase == "weigh" and scored_ids:
        parts: list[str] = []
        seen: set[str] = set()
        for idea in sorted(board.get("ideas", []), key=lambda i: _id_num(i.get("id", ""))):
            iid = idea.get("id")
            if iid in seen or iid not in scored_ids or idea.get("status") != "live":
                continue
            seen.add(iid)
            total = _total(idea.get("scores", {}).get(persona))
            parts.append(f"{iid}={total if total is not None else 0}")
        if parts:
            deltas.append(f"weigh {persona}: " + " ".join(parts))
        missing = [i.get("id") for i in board.get("ideas", []) if i.get("status") == "live" and i.get("id") not in seen]
        if missing:
            deltas.append(f"weigh {persona}: missing {', '.join(missing)}")

    return deltas, rejections


def _mark_done(board: dict[str, Any], phase: str, persona: str) -> None:
    done = board.setdefault("done", {})
    done.setdefault(phase, [])
    if persona not in done[phase]:
        done[phase].append(persona)


def _summary(board: dict[str, Any]) -> str:
    live = merged = dropped = failed = 0
    for idea in board.get("ideas", []):
        status = idea.get("status")
        if status == "live":
            live += 1
        elif status == "merged":
            merged += 1
        elif status == "dropped":
            dropped += 1
        elif status == "failed":
            failed += 1
    return f"ideas: {live} live, {merged} merged, {dropped} dropped, {failed} failed | phase {board.get('phase', '?')}"


def _group_phase(board: dict[str, Any], sim: float) -> None:
    threshold = dup_threshold(board, sim)
    live = [i for i in board.get("ideas", []) if i.get("status") == "live"]
    vectors = board.get("vectors", {})
    if not live or not any(vectors.get(i.get("id")) for i in live):
        _warn_embed_off()
        print("group: skipped (embeddings off)")
        return
    live.sort(key=lambda i: _id_num(i.get("id", "")))
    survivors: list[dict[str, Any]] = []
    for idea in live:
        iid = idea.get("id")
        vec = vectors.get(iid)
        if not vec:
            survivors.append(idea)
            continue
        merge_target = None
        best_sim = -1.0
        for target in survivors:
            tvec = vectors.get(target.get("id"))
            if not tvec:
                continue
            s = float(similarity.cosine(vec, tvec))
            if s >= threshold and s > best_sim:
                best_sim = s
                merge_target = target
        if merge_target is not None:
            idea["status"] = "merged"
            merge_target.setdefault("aka", []).append(idea.get("title", ""))
            merge_target.setdefault("merged_from", []).append(iid)
            for child in board.get("ideas", []):
                if child.get("parent") == iid:
                    child["parent"] = merge_target.get("id")
            print(f"group: {iid} merged into {merge_target.get('id')} ({best_sim:.2f})")
        else:
            survivors.append(idea)


def _compute_disputed(board: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for idea in board.get("ideas", []):
        if idea.get("status") != "live":
            continue
        scores = idea.get("scores", {})
        ta = _total(scores.get("A"))
        tb = _total(scores.get("B"))
        if ta is not None and tb is not None and abs(ta - tb) >= 4:
            out.append(idea.get("id", ""))
    out.sort(key=_id_num)
    return out


def _report(board: dict[str, Any]) -> None:
    live = [i for i in board.get("ideas", []) if i.get("status") == "live"]
    live.sort(key=lambda i: (_mean_total(i), _id_num(i.get("id", ""))), reverse=True)
    for rank, idea in enumerate(live, start=1):
        scores = idea.get("scores", {})
        ta = _total(scores.get("A"))
        tb = _total(scores.get("B"))
        mean = _mean_total(idea)
        check = _last_check(idea)
        chk = "chk -" if not check else ("chk ok" if check.get("ok") else "chk FAIL")
        att = len(idea.get("attacks", []))
        dispute = ""
        if ta is not None and tb is not None and abs(ta - tb) >= 4:
            dispute = " !dispute"
        a_txt = str(ta) if ta is not None else "-"
        b_txt = str(tb) if tb is not None else "-"
        title = trunc(str(idea.get("title", "")), 80)
        print(f"#{rank} {idea.get('id', '?')}  A{a_txt} B{b_txt} mean{mean:.1f}  {chk}  att{att}{dispute}  {_author_label(idea)}  {title}")
    merged = sum(1 for i in board.get("ideas", []) if i.get("status") == "merged")
    dropped = sum(1 for i in board.get("ideas", []) if i.get("status") == "dropped")
    print(f"merged: {merged}, dropped: {dropped}")
    failed_ids = [i.get("id", "?") for i in board.get("ideas", []) if i.get("status") == "failed"]
    print("failed: " + (", ".join(failed_ids) if failed_ids else "-"))
    proposals = [
        i.get("id", "")
        for i in live
        if any(_total(i.get("scores", {}).get(seat)) is not None for seat in ("A", "B"))
        and not any(c.get("ok") is False for c in i.get("checks", []))
    ][:3]
    print("proposals: " + (", ".join(proposals) if proposals else "-"))


def _read_moves(path: str) -> list[Any]:
    if path == "-":
        text = sys.stdin.read()
    else:
        text = Path(path).read_text(encoding="utf-8")
    data = json.loads(text)
    if not isinstance(data, list):
        raise ValueError("moves must be a JSON array")
    return data


def cmd_run(args: argparse.Namespace) -> int:
    board = _load_board(args.board)
    board["n"] = args.n
    try:
        while True:
            phase = board.get("phase", "diverge")
            if phase in LLM_PHASES:
                for persona in ("B", "A"):
                    if persona in board.get("done", {}).get(phase, []):
                        continue
                    if phase == "reply":
                        needs_reply = False
                        for idea in board.get("ideas", []):
                            if (
                                idea.get("status") == "live"
                                and idea.get("author") == persona
                                and idea.get("attacks")
                                and not any(r.get("by") == persona for r in idea.get("replies", []))
                            ):
                                needs_reply = True
                                break
                        if not needs_reply:
                            _mark_done(board, "reply", persona)
                            _save_board(board, args.board)
                            continue
                    cfg = persona_config(board, persona)
                    if cfg.get("model") == "self":
                        _print_self_step(board, phase, persona)
                        _save_board(board, args.board)
                        print(_summary(board))
                        return 0
                    prompt = build_prompt(board, phase, persona)
                    effort = cfg.get("effort") or args.effort
                    reply = call_llm(prompt, effort, cfg)
                    _append_log(args.board, f"=== {phase} {persona} prompt ===\n{prompt}\n=== reply ===\n{reply}")
                    moves = parse_moves(reply)
                    if not isinstance(moves, list):
                        moves = []
                    deltas, rejections = apply_moves(board, phase, persona, moves, args.sim)
                    for line in deltas:
                        print(line)
                    if rejections:
                        print(f"{phase} {persona} rejected {len(rejections)}: " + "; ".join(rejections))
                    _mark_done(board, phase, persona)
                    _save_board(board, args.board)

                if phase == "diverge":
                    board["phase"] = "extend"
                elif phase == "extend":
                    board["phase"] = "group"
                elif phase == "attack":
                    board["phase"] = "reply"
                elif phase == "reply":
                    board["phase"] = "check"
                elif phase == "weigh":
                    board["disputed"] = _compute_disputed(board)
                    board["phase"] = "rescore" if board["disputed"] else "report"
                elif phase == "rescore":
                    board["phase"] = "report"
                _save_board(board, args.board)
            elif phase == "group":
                _group_phase(board, args.sim)
                board["phase"] = "attack"
                _save_board(board, args.board)
            elif phase == "check":
                print("stop: checkpoint — record VERIFIED/FAILED with apply --as claude, then run again")
                board["phase"] = "weigh"
                _save_board(board, args.board)
                print(_summary(board))
                return 0
            elif phase == "report":
                _report(board)
                print("stop: done")
                _save_board(board, args.board)
                print(_summary(board))
                return 0
            else:
                _save_board(board, args.board)
                print(_summary(board))
                return 0
    except LLMUnreachable as exc:
        print(f"stop: llm unreachable ({exc})")
        return 1
    return 0


def cmd_apply(args: argparse.Namespace) -> int:
    board = _load_board(args.board)
    persona = getattr(args, "as")
    phase = board.get("phase", "diverge")
    if persona in ("A", "B"):
        if phase not in LLM_PHASES:
            print(f"error: {phase} is not a persona phase")
            return 2
        if persona in board.get("done", {}).get(phase, []):
            print(f"error: {persona} already played {phase}")
            return 2
    try:
        moves = _read_moves(args.moves)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: invalid moves: {exc}")
        return 2
    deltas, rejections = apply_moves(board, phase, persona, moves, args.sim)
    for line in deltas:
        print(line)
    if rejections:
        print(f"{phase} {persona} rejected {len(rejections)}: " + "; ".join(rejections))
    if persona in ("A", "B"):
        _mark_done(board, phase, persona)
    _save_board(board, args.board)
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    board = _load_board(args.board)
    _report(board)
    return 0


def cmd_close(args: argparse.Namespace) -> int:
    board = _load_board(args.board)
    chosen = {x.strip() for x in args.chosen.split(",") if x.strip()} if args.chosen else set()
    out_dir = Path.home() / ".local" / "share" / "rethink"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "ideas.jsonl"
    with out_path.open("a", encoding="utf-8") as fh:
        for idea in board.get("ideas", []):
            scores = idea.get("scores", {})
            ta = _total(scores.get("A"))
            tb = _total(scores.get("B"))
            totals = [t for t in (ta, tb) if t is not None]
            score = sum(totals) / len(totals) if totals else 0.0
            check = _last_check(idea)
            status = idea.get("status", "live")
            result = (check or {}).get("result", "")
            if status == "failed":
                result = idea.get("fail_reason") or result
            record = {
                "ts": time.time(),
                "goal": board.get("goal", ""),
                "axis": board.get("axis", ""),
                "id": idea.get("id"),
                "title": idea.get("title"),
                "gain": idea.get("gain"),
                "verify": idea.get("verify"),
                "breaks": idea.get("breaks"),
                "status": status,
                "outcome": "failed" if status == "failed" else ("dropped" if status == "dropped" else status),
                "n_attacks": len(idea.get("attacks", [])),
                "author": idea.get("author"),
                "novelty": 0.0,
                "score": score,
                "result": result,
                "chosen": idea.get("id") in chosen,
                "mode": "storm",
                "parent": idea.get("parent"),
                "total_A": ta if ta is not None else 0,
                "total_B": tb if tb is not None else 0,
            }
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="storm.py")
    sub = parser.add_subparsers(dest="cmd", required=True)

    run_p = sub.add_parser("run")
    run_p.add_argument("board")
    run_p.add_argument("--effort", default="medium")
    run_p.add_argument("--sim", type=float, default=0.90)
    run_p.add_argument("--n", type=int, default=4)

    apply_p = sub.add_parser("apply")
    apply_p.add_argument("board")
    apply_p.add_argument("moves")
    apply_p.add_argument("--as", dest="as", choices=["A", "B", "claude"], required=True)
    apply_p.add_argument("--sim", type=float, default=0.90)

    report_p = sub.add_parser("report")
    report_p.add_argument("board")

    close_p = sub.add_parser("close")
    close_p.add_argument("board")
    close_p.add_argument("--chosen", default=None)
    close_p.add_argument("--dataset", default=None)

    args = parser.parse_args(argv)
    if args.cmd == "run":
        return cmd_run(args)
    if args.cmd == "apply":
        return cmd_apply(args)
    if args.cmd == "report":
        return cmd_report(args)
    if args.cmd == "close":
        return cmd_close(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())
