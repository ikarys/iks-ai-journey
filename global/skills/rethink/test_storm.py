import contextlib
import io
import json
import os
import re
import sys
import tempfile
import types
from pathlib import Path

for _name in ("similarity",):
    if _name not in sys.modules:
        try:
            __import__(_name)
        except Exception:
            sys.modules[_name] = types.ModuleType(_name)

import similarity
import storm

VEC_DIM = 64
_VECTORS: dict[str, list[float]] = {}
CALLS: list[str] = []
REPLY_QUEUE: list[str] = []


def _basis(idx: int, key: str) -> list[float]:
    v = [0.0] * VEC_DIM
    if idx < VEC_DIM:
        v[idx] = 1.0
        return v
    h = bytes(b % 251 for b in key.encode("utf-8"))
    while len(h) < VEC_DIM:
        h += h
    vals = [b / 250.0 for b in h[:VEC_DIM]]
    norm = sum(x * x for x in vals) ** 0.5
    if norm == 0.0:
        vals[0] = 1.0
        norm = 1.0
    return [x / norm for x in vals]


def _vec_for(text: str) -> list[float]:
    key = str(text)
    if key not in _VECTORS:
        _VECTORS[key] = _basis(len(_VECTORS), key)
    return _VECTORS[key]


def _embed(texts):
    return [_vec_for(t) for t in texts]


def _cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(y * y for y in b) ** 0.5
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def _max_similarity(vec, others):
    best = -1.0
    idx = 0
    for i, other in enumerate(others):
        s = _cosine(vec, other)
        if s > best:
            best = s
            idx = i
    return float(best), idx


def _load_board(path):
    p = Path(path)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {}


def _save_board(board, path):
    Path(path).write_text(json.dumps(board), encoding="utf-8")


def _new_id(board):
    nums = [0]
    for idea in board.get("ideas", []):
        try:
            nums.append(int(str(idea.get("id", "")).lstrip("Ii")))
        except Exception:
            pass
    return f"I{max(nums) + 1}"


def _idea_by_id(board, iid):
    for idea in board.get("ideas", []):
        if idea.get("id") == iid:
            return idea
    return None


def _persona_config(board, persona):
    cfg = {"name": persona, "angle": "test", "model": "llm", "effort": "low"}
    if board.get("self_rescore") and board.get("phase") == "rescore" and persona == "B":
        cfg["model"] = "self"
    cfg.update(board.get("persona_configs", {}).get(persona, {}))
    return cfg


def _check_text(value, field, limit, non_empty=False):
    return value


def _trunc(s, n):
    return str(s)[:n]


def _warn_once(*args, **kwargs):
    return None


def _dup_threshold(board, sim):
    return float(sim)


def _parse_moves(reply):
    text = str(reply)
    m = re.search(r"```json\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1)
    return json.loads(text)


def _call_llm(prompt, effort, persona_cfg=None):
    CALLS.append(str(prompt))
    if REPLY_QUEUE:
        return REPLY_QUEUE.pop(0)
    return "```json\n[]\n```"


similarity.embed = _embed
similarity.cosine = _cosine
similarity.max_similarity = _max_similarity

storm.load_board = _load_board
storm.save_board = _save_board
storm.new_id = _new_id
storm.idea_by_id = _idea_by_id
storm.persona_config = _persona_config
storm.check_text = _check_text
storm.trunc = _trunc
storm.warn_once = _warn_once
storm.dup_threshold = _dup_threshold
storm.parse_moves = _parse_moves
storm.call_llm = _call_llm
storm.MAX_WORDS = 20
storm.MAX_VERIFY_WORDS = 20
storm.MAX_ATTACK_WORDS = 20
storm.DEFAULT_SIM = 0.5
storm.LLMUnreachable = Exception

storm._load_prompt = lambda name: f"PHASE {name.split('_')[1].split('.')[0]}"


def reset_state() -> None:
    global CALLS, REPLY_QUEUE
    CALLS = []
    REPLY_QUEUE = []
    _VECTORS.clear()


def fence(moves) -> str:
    return "```json\n" + json.dumps(moves) + "\n```"


def make_idea(iid, title, author, parent=None, status="live", scores=None, checks=None, attacks=None):
    return {
        "id": iid,
        "title": title,
        "gain": f"gain {title}",
        "verify": f"verify {title}",
        "breaks": "none",
        "author": author,
        "parent": parent,
        "status": status,
        "aka": [],
        "merged_from": [],
        "attacks": attacks or [],
        "checks": checks or [],
        "scores": scores or {},
    }


def make_board(ideas=None, phase="diverge", done=None, disputed=None, personas=None, extra=None):
    board = {
        "phase": phase,
        "n": 4,
        "done": done or {},
        "ideas": ideas or [],
        "vectors": {},
        "disputed": disputed or [],
        "goal": "goal",
        "axis": "axis",
        "constraints": "constraints",
        "context": "context",
        "persona_configs": personas or {},
    }
    if extra:
        board.update(extra)
    return board


def write_board(tmp, board, name="board.json"):
    p = Path(tmp) / name
    p.write_text(json.dumps(board), encoding="utf-8")
    return str(p)


def write_moves(tmp, moves, name="moves.json"):
    p = Path(tmp) / name
    p.write_text(json.dumps(moves), encoding="utf-8")
    return str(p)


def cli(*args, board_path=None):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = storm.main([str(a) for a in args])
    out = buf.getvalue()
    board = _load_board(board_path) if board_path else None
    return code, out, board


def test_diverge():
    reset_state()
    with tempfile.TemporaryDirectory() as tmp:
        board = make_board(phase="diverge", personas={"A": {"model": "self"}})
        bp = write_board(tmp, board)

        moves = [
            {"op": "ADD", "title": "alpha", "gain": "gain alpha", "verify": "v alpha", "breaks": "none"},
            {"op": "ADD", "title": "beta", "gain": "gain beta", "verify": "v beta", "breaks": "none"},
            {"op": "ADD", "title": "alpha", "gain": "gain alpha", "verify": "v alpha dup", "breaks": "none"},
            {"op": "ADD", "title": "gamma", "gain": "gain gamma", "verify": "v gamma", "breaks": "none"},
            {"op": "ADD", "title": "delta", "gain": "gain delta", "verify": "v delta", "breaks": "none"},
            {"op": "ADD", "title": "epsilon", "gain": "gain epsilon", "verify": "v epsilon", "breaks": "none"},
        ]
        REPLY_QUEUE.append(fence(moves))

        code, out, board = cli("run", bp, "--n", "4", "--sim", "0.5", board_path=bp)
        assert code == 0
        assert "stop: self-step diverge A" in out
        assert "ADD quota exceeded" in out
        assert "duplicate" in out
        assert len([i for i in board["ideas"] if i["author"] == "B"]) == 4

        amoves = [
            {"op": "ADD", "title": "a1", "gain": "gain a1", "verify": "v a1", "breaks": "none"},
            {"op": "ADD", "title": "a2", "gain": "gain a2", "verify": "v a2", "breaks": "none"},
            {"op": "ADD", "title": "a3", "gain": "gain a3", "verify": "v a3", "breaks": "none"},
        ]
        mp = write_moves(tmp, amoves)
        code, out, board = cli("apply", bp, mp, "--as", "A", "--sim", "0.5", board_path=bp)
        assert code == 0
        assert len([i for i in board["ideas"] if i["author"] == "A"]) == 3

        code, out, _ = cli("apply", bp, mp, "--as", "A", "--sim", "0.5")
        assert code == 2
        assert "already played" in out


def test_extend():
    reset_state()
    with tempfile.TemporaryDirectory() as tmp:
        board = make_board(
            phase="extend",
            ideas=[make_idea("I1", "parent idea", "B"), make_idea("I2", "own idea", "A")],
        )
        bp = write_board(tmp, board)

        moves = [
            {"op": "EXTEND", "id": "I2", "title": "child own", "gain": "gain child own", "verify": "v", "breaks": "none"},
            {"op": "EXTEND", "id": "I1", "title": "parent idea", "gain": "gain parent idea", "verify": "v2", "breaks": "none"},
            {"op": "EXTEND", "id": "I1", "title": "child two", "gain": "gain child two", "verify": "v3", "breaks": "none"},
            {"op": "EXTEND", "id": "I1", "title": "child three", "gain": "gain child three", "verify": "v4", "breaks": "none"},
        ]
        mp = write_moves(tmp, moves)

        code, out, board = cli("apply", bp, mp, "--as", "A", "--sim", "0.5", board_path=bp)
        assert code == 0
        assert "not partner's idea" in out
        assert "EXTEND quota exceeded" in out

        children = [i for i in board["ideas"] if i.get("parent") == "I1"]
        assert len(children) == 2
        assert children[0]["author"] == "A"
        assert children[0]["status"] == "live"


def test_group():
    reset_state()
    with tempfile.TemporaryDirectory() as tmp:
        ideas = [
            make_idea("I1", "one", "B"),
            make_idea("I2", "two", "A"),
            make_idea("I3", "child", "A", parent="I2"),
        ]
        board = make_board(phase="group", ideas=ideas)
        t1 = "one. gain one"
        t2 = "two. gain two"
        t3 = "child. gain child"
        _VECTORS[t1] = [1.0, 0.0, 0.0, 0.0]
        _VECTORS[t2] = [1.0, 0.0, 0.0, 0.0]
        _VECTORS[t3] = [0.0, 1.0, 0.0, 0.0]
        board["vectors"] = {"I1": _VECTORS[t1], "I2": _VECTORS[t2], "I3": _VECTORS[t3]}
        bp = write_board(tmp, board)

        REPLY_QUEUE.extend([fence([]), fence([])])
        code, out, board = cli("run", bp, "--sim", "0.5", board_path=bp)
        assert code == 0
        assert "group: I2 merged into I1" in out

        i1 = _idea_by_id(board, "I1")
        i2 = _idea_by_id(board, "I2")
        i3 = _idea_by_id(board, "I3")
        assert i2["status"] == "merged"
        assert "two" in i1["aka"]
        assert "I2" in i1["merged_from"]
        assert i3["parent"] == "I1"


def test_attack():
    reset_state()
    with tempfile.TemporaryDirectory() as tmp:
        ideas = [
            make_idea("I1", "own", "A"),
            make_idea("I2", "partner", "B"),
            make_idea("I3", "extension", "B", parent="I2"),
        ]
        board = make_board(phase="attack", ideas=ideas)
        bp = write_board(tmp, board)

        moves = [
            {"op": "ATTACK", "id": "I1", "text": "own fail"},
            {"op": "ATTACK", "id": "I2", "text": "hit one"},
            {"op": "ATTACK", "id": "I3", "text": "hit two"},
            {"op": "ATTACK", "id": "I2", "text": "hit three"},
            {"op": "ATTACK", "id": "I2", "text": "hit four"},
        ]
        mp = write_moves(tmp, moves)

        code, out, board = cli("apply", bp, mp, "--as", "A", "--sim", "0.5", board_path=bp)
        assert code == 0
        assert "not partner's idea" in out
        assert "ATTACK quota exceeded" in out

        i2 = _idea_by_id(board, "I2")
        i3 = _idea_by_id(board, "I3")
        assert len(i2["attacks"]) == 2
        assert len(i3["attacks"]) == 1
        assert all(a["by"] == "A" for a in i2["attacks"])


def test_check():
    reset_state()
    with tempfile.TemporaryDirectory() as tmp:
        board = make_board(phase="check", ideas=[make_idea("I1", "one", "A"), make_idea("I2", "two", "B")])
        bp = write_board(tmp, board)

        code, out, board = cli("run", bp, "--sim", "0.5", board_path=bp)
        assert code == 0
        assert "stop: checkpoint" in out
        assert board["phase"] == "weigh"

        mp1 = write_moves(tmp, [{"op": "VERIFIED", "id": "I1", "result": "ok"}])
        code, out, board = cli("apply", bp, mp1, "--as", "claude", "--sim", "0.5", board_path=bp)
        assert code == 0
        i1 = _idea_by_id(board, "I1")
        assert i1["checks"][-1]["ok"] is True

        mp2 = write_moves(tmp, [{"op": "FAILED", "id": "I2", "result": "bad"}])
        code, out, board = cli("apply", bp, mp2, "--as", "claude", "--sim", "0.5", board_path=bp)
        assert code == 0
        i2 = _idea_by_id(board, "I2")
        assert i2["status"] == "failed"
        assert i2["fail_reason"] == "bad"
        assert "1 failed" in storm._summary(board)

        score_move = {
            "op": "SCORE",
            "id": "I2",
            "gain": 1,
            "risk": 1,
            "reversibility": 1,
            "cost": 1,
            "why": "no",
        }
        _, rejections = storm.apply_moves(board, "weigh", "A", [score_move], 0.5)
        assert "SCORE I2 failed" in rejections

        mp4 = write_moves(tmp, [{"op": "VERIFIED", "id": "I2", "result": "fixed"}])
        code, out, board = cli("apply", bp, mp4, "--as", "claude", "--sim", "0.5", board_path=bp)
        assert code == 0
        i2 = _idea_by_id(board, "I2")
        assert i2["status"] == "live"


def test_weigh():
    reset_state()
    with tempfile.TemporaryDirectory() as tmp:
        board = make_board(phase="weigh", ideas=[make_idea("I1", "one", "A"), make_idea("I2", "two", "B")])
        bp = write_board(tmp, board)
        REPLY_QUEUE.extend([
            fence([{"op": "SCORE", "id": "I1", "gain": 5, "risk": 2, "reversibility": 4, "cost": 3, "why": "b"}]),
            fence([
                {"op": "SCORE", "id": "I1", "gain": 5, "risk": 2, "reversibility": 4, "cost": 3, "why": "a"},
                {"op": "SCORE", "id": "I2", "gain": 3, "risk": 3, "reversibility": 3, "cost": 3, "why": "a2"},
            ]),
        ])
        code, out, board = cli("run", bp, "--sim", "0.5", board_path=bp)
        assert code == 0
        assert board["phase"] == "report"
        assert "missing I2" in out
        i1 = _idea_by_id(board, "I1")
        assert storm._total(i1["scores"]["B"]) == 16
        assert storm._total(i1["scores"]["A"]) == 16

        reset_state()
        board2 = make_board(
            phase="weigh",
            ideas=[make_idea("I1", "one", "A"), make_idea("I2", "two", "B")],
            extra={"self_rescore": True},
        )
        bp2 = write_board(tmp, board2, "board2.json")
        REPLY_QUEUE.extend([
            fence([
                {"op": "SCORE", "id": "I1", "gain": 5, "risk": 1, "reversibility": 5, "cost": 1, "why": "b high"},
                {"op": "SCORE", "id": "I2", "gain": 2, "risk": 3, "reversibility": 2, "cost": 3, "why": "b mid"},
            ]),
            fence([
                {"op": "SCORE", "id": "I1", "gain": 3, "risk": 1, "reversibility": 4, "cost": 3, "why": "a low"},
                {"op": "SCORE", "id": "I2", "gain": 2, "risk": 3, "reversibility": 2, "cost": 3, "why": "a mid"},
            ]),
        ])
        code, out, board = cli("run", bp2, "--sim", "0.5", board_path=bp2)
        assert code == 0
        assert board["phase"] == "rescore"
        assert board["disputed"] == ["I1"]


def test_rescore():
    reset_state()
    with tempfile.TemporaryDirectory() as tmp:
        board = make_board(
            phase="rescore",
            ideas=[make_idea("I1", "disputed", "A"), make_idea("I2", "calm", "B")],
            disputed=["I1"],
        )
        bp = write_board(tmp, board)

        moves = [
            {"op": "RESCORE", "id": "I2", "gain": 4, "risk": 2, "reversibility": 4, "cost": 2, "why": "no"},
            {"op": "RESCORE", "id": "I1", "gain": 5, "risk": 1, "reversibility": 5, "cost": 1, "why": "yes"},
        ]
        mp = write_moves(tmp, moves)
        code, out, board = cli("apply", bp, mp, "--as", "A", "--sim", "0.5", board_path=bp)
        assert code == 0
        assert "RESCORE I2 not disputed" in out
        assert "rescore A: I1" in out
        i1 = _idea_by_id(board, "I1")
        assert storm._total(i1["scores"]["A"]) == 20

        empty_mp = write_moves(tmp, [], "empty.json")
        code, out, _ = cli("apply", bp, empty_mp, "--as", "B", "--sim", "0.5")
        assert code == 0


def test_report():
    reset_state()
    with tempfile.TemporaryDirectory() as tmp:
        i1 = make_idea("I1", "live", "A")
        i2 = make_idea("I2", "failed", "B")
        i2["status"] = "failed"
        i2["fail_reason"] = "bad"
        i3 = make_idea("I3", "dropped", "A")
        i3["status"] = "dropped"
        i3["drop_reason"] = "no"
        i4 = make_idea("I4", "merged", "B")
        i4["status"] = "merged"
        i4["merged_from"] = ["I1"]
        board = make_board(phase="report", ideas=[i1, i2, i3, i4])
        bp = write_board(tmp, board)

        code, out, board = cli("run", bp, "--sim", "0.5", board_path=bp)
        assert code == 0
        assert "merged: 1, dropped: 1" in out
        assert "failed: I2" in out
        assert "stop: done" in out


def test_close():
    reset_state()
    with tempfile.TemporaryDirectory() as tmp:
        board = make_board(
            phase="report",
            ideas=[make_idea("I1", "one", "A"), make_idea("I2", "two", "B")],
        )
        bp = write_board(tmp, board)
        dataset = Path(tmp) / "dataset.jsonl"

        old_home = storm.Path.home
        storm.Path.home = staticmethod(lambda: Path(tmp))
        try:
            code, out, _ = cli("close", bp, "--dataset", str(dataset))
        finally:
            storm.Path.home = old_home

        assert code == 0
        out_path = Path(tmp) / ".local" / "share" / "rethink" / "ideas.jsonl"
        assert out_path.exists()
        lines = [json.loads(line) for line in out_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        assert len(lines) == 2
        assert all(x["mode"] == "storm" for x in lines)


def test_embeddings_off():
    reset_state()
    with tempfile.TemporaryDirectory() as tmp:
        board = make_board(phase="diverge", ideas=[make_idea("I1", "one", "B")])
        board["vectors"] = {}
        bp = write_board(tmp, board)

        def boom(texts):
            raise OSError("embed off")

        old_embed = similarity.embed
        similarity.embed = boom
        try:
            moves = [{"op": "ADD", "title": "new idea", "gain": "gain new", "verify": "v", "breaks": "none"}]
            mp = write_moves(tmp, moves)
            code, out, board = cli("apply", bp, mp, "--as", "A", "--sim", "0.5", board_path=bp)
            assert code == 0
            assert len([i for i in board["ideas"] if i["author"] == "A"]) == 1

            board["phase"] = "group"
            _save_board(board, bp)
            REPLY_QUEUE.extend([fence([]), fence([])])
            code, out, board = cli("run", bp, "--sim", "0.5", board_path=bp)
            assert code == 0
            assert "group: skipped" in out
        finally:
            similarity.embed = old_embed


def test_reply():
    reset_state()
    with tempfile.TemporaryDirectory() as tmp:
        idea = make_idea("I1", "one", "A")
        idea["attacks"] = [{"by": "B", "text": "attack"}]
        board = make_board(phase="reply", ideas=[idea])
        bp = write_board(tmp, board)

        mp = write_moves(tmp, [
            {"op": "REPLY", "id": "I1", "answer": "mechanism", "verify": "check"},
            {"op": "REPLY", "id": "I1", "answer": "again"},
        ])
        code, out, board = cli("apply", bp, mp, "--as", "A", "--sim", "0.5", board_path=bp)
        assert code == 0
        i1 = _idea_by_id(board, "I1")
        assert len(i1["replies"]) == 1 and i1["replies"][0]["text"] == "mechanism"
        assert "reply A: REPLY I1 mechanism" in out
        assert "REPLY I1 already answered" in out

        mp2 = write_moves(tmp, [{"op": "REPLY", "id": "I1", "answer": "partner"}])
        code, out, board = cli("apply", bp, mp2, "--as", "B", "--sim", "0.5", board_path=bp)
        assert code == 0
        assert "REPLY I1 not your idea" in out
        assert len(_idea_by_id(board, "I1")["replies"]) == 1

        rendered = storm.render_board(board, "A")
        assert "reply: mechanism" in rendered


if __name__ == "__main__":
    test_diverge()
    test_extend()
    test_group()
    test_attack()
    test_reply()
    test_check()
    test_weigh()
    test_rescore()
    test_report()
    test_close()
    test_embeddings_off()
    print("ok")
