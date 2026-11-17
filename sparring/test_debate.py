#!/usr/bin/env python3

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import debate
import similarity


def base_board(tmp: Path, **overrides) -> tuple[Path, dict]:
    board = {
        "goal": "goal",
        "axis": "axis",
        "constraints": "constraints",
        "context": "context",
        "personas": [
            {"name": "A", "angle": "angleA"},
            {"name": "B", "angle": "angleB"},
        ],
        "ideas": [],
        "turn": 0,
        "next_id": 1,
        "vectors": {},
        "angle_notes": [],
    }
    board.update(overrides)
    path = tmp / "board.json"
    path.write_text(json.dumps(board, indent=1, ensure_ascii=False), encoding="utf-8")
    return path, board


def add_idea(board: dict, title: str = "t", gain: str = "g", verify: str = "test 1", author: str = "A", status: str = "open") -> dict:
    idea_id = f"I{board['next_id']}"
    board["next_id"] += 1
    idea = {
        "id": idea_id,
        "title": title,
        "gain": gain,
        "verify": verify,
        "breaks": "b",
        "status": status,
        "attacks": [],
        "reason": "",
        "author": author,
        "turn": 0,
        "novelty": 1.0,
        "score": 0.5,
        "result": "",
    }
    board["ideas"].append(idea)
    board["vectors"][idea_id] = [1.0, 0.0]
    return idea


def make_fake_embed():
    mapping: dict[str, int] = {}

    def fake_embed(texts: list[str]) -> list[list[float]]:
        out = []
        for text in texts:
            if text not in mapping:
                mapping[text] = len(mapping)
            vec = [0.0] * 16
            vec[mapping[text] % 16] = 1.0
            out.append(vec)
        return out

    return fake_embed


def test_schedule() -> None:
    assert debate.schedule(0) == ("A", "proposer")
    assert debate.schedule(1) == ("B", "critic")
    assert debate.schedule(2) == ("B", "proposer")
    assert debate.schedule(3) == ("A", "critic")


def test_parse_moves() -> None:
    text = 'noise ```json\n[{"op":"ADD"}]``` more ```json\n[{"op":"ATTACK","id":"I1"}]```'
    assert debate.parse_moves(text) == [{"op": "ATTACK", "id": "I1"}]
    assert debate.parse_moves("garbage") == []
    assert debate.parse_moves("") == []
    assert debate.parse_moves('[{"op":"ADD"}]') == [{"op": "ADD"}]


def test_validation() -> None:
    old_embed = similarity.embed
    similarity.embed = make_fake_embed()
    try:
        _, board = base_board(Path(tempfile.mkdtemp()))

        applied, rejected = debate.apply_moves(board, [{"op": "ADD", "title": "t", "gain": "g"}], "A", "proposer", 0)
        assert len(rejected) == 1
        assert "verify" in rejected[0]

        long_title = " ".join(["x"] * 41)
        applied, rejected = debate.apply_moves(
            board,
            [{"op": "ADD", "title": long_title, "gain": "g", "verify": "v", "breaks": "b"}],
            "A",
            "proposer",
            0,
        )
        assert len(rejected) == 1
        assert "too long" in rejected[0]

        moves = [
            {"op": "ADD", "title": f"t{i}", "gain": "g", "verify": "test", "breaks": "b"}
            for i in range(4)
        ]
        applied, rejected = debate.apply_moves(board, moves, "A", "proposer", 0, limit=3)
        assert len(applied) == 3
        assert len(rejected) == 1
        assert "too many ops" in rejected[0]

        applied, rejected = debate.apply_moves(
            board,
            [{"op": "ADD", "title": "t", "gain": "g", "verify": "test", "breaks": "b"}],
            "B",
            "critic",
            1,
        )
        assert len(rejected) == 1
        assert "not allowed" in rejected[0]

        board2 = {"ideas": [], "vectors": {}, "next_id": 1}
        add_idea(board2, title="own", author="A")
        applied, rejected = debate.apply_moves(board2, [{"op": "ATTACK", "id": "I1", "text": "bad"}], "A", "critic", 3)
        assert len(rejected) == 1
        assert "own idea" in rejected[0]

        applied, rejected = debate.apply_moves(board2, [{"op": "ATTACK", "id": "I9", "text": "bad"}], "B", "critic", 1)
        assert len(rejected) == 1
        assert "unknown id" in rejected[0]
    finally:
        similarity.embed = old_embed


def test_duplicate_and_merge() -> None:
    old_embed = similarity.embed
    similarity.embed = make_fake_embed()
    try:
        _, board = base_board(Path(tempfile.mkdtemp()))

        applied, rejected = debate.apply_moves(
            board,
            [{"op": "ADD", "title": "alpha", "gain": "beta", "verify": "test", "breaks": "b"}],
            "A",
            "proposer",
            0,
            sim=0.86,
        )
        assert applied == ["ADD I1: alpha"]
        assert rejected == []

        applied, rejected = debate.apply_moves(
            board,
            [{"op": "ADD", "title": "alpha", "gain": "beta", "verify": "test", "breaks": "b"}],
            "A",
            "proposer",
            2,
            sim=0.86,
        )
        assert len(rejected) == 1
        assert "duplicate of I1" in rejected[0]

        applied, rejected = debate.apply_moves(
            board,
            [{"op": "ADD", "title": "gamma", "gain": "delta", "verify": "test", "breaks": "b"}],
            "A",
            "proposer",
            2,
            sim=0.86,
        )
        assert applied == ["ADD I2: gamma"]

        applied, rejected = debate.apply_moves(
            board,
            [
                {
                    "op": "MERGE",
                    "ids": ["I1", "I2"],
                    "title": "merged",
                    "gain": "merged gain",
                    "verify": "test",
                    "breaks": "b",
                }
            ],
            "A",
            "proposer",
            4,
            sim=0.86,
        )
        assert applied == ["MERGE I3 from I1,I2: merged"]
        ideas = {i["id"]: i for i in board["ideas"]}
        assert ideas["I1"]["status"] == "dropped"
        assert ideas["I1"]["reason"] == "merged into I3"
        assert ideas["I2"]["status"] == "dropped"
        assert ideas["I3"]["status"] == "open"
    finally:
        similarity.embed = old_embed


def test_run_stalled() -> None:
    old_llm = debate.call_llm
    old_embed = similarity.embed
    marker = "RAW_REPLY_MARKER_DO_NOT_PRINT"

    def fake_llm(prompt: str, effort: str, persona_cfg: dict | None = None) -> str:
        return f"```json\n[]\n```\n{marker}"

    def fake_embed(texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0] for _ in texts]

    debate.call_llm = fake_llm
    similarity.embed = fake_embed
    try:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            path, _ = base_board(tmp_path)
            args = argparse.Namespace(board=str(path), turns=4, effort="low", sim=0.86, budget=16)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                debate.cmd_run(args)
            text = out.getvalue()
            assert "stop: stalled" in text
            assert marker not in text
            assert (tmp_path / "debate.log").exists()
            board = json.loads((tmp_path / "board.json").read_text(encoding="utf-8"))
            # T0 proposer [], T1 critic skipped (empty board, not a stall), T2 proposer [].
            assert board["turn"] == 3
            assert "T1 B/critic skipped" in text
    finally:
        debate.call_llm = old_llm
        similarity.embed = old_embed


def test_breaks_normalised() -> None:
    old_embed = similarity.embed
    similarity.embed = make_fake_embed()
    try:
        _, board = base_board(Path(tempfile.mkdtemp()))
        applied, rejected = debate.apply_moves(
            board, [{"op": "ADD", "title": "t", "gain": "g", "verify": "time it", "breaks": []}], "A", "proposer", 0
        )
        assert not rejected and board["ideas"][0]["breaks"] == "none"
    finally:
        similarity.embed = old_embed


def test_apply_supervisor_moves() -> None:
    old_embed = similarity.embed
    similarity.embed = make_fake_embed()
    try:
        _, board = base_board(Path(tempfile.mkdtemp()))
        i1 = add_idea(board, title="one", author="A")
        i2 = add_idea(board, title="two", author="B")

        moves = [
            {"op": "VERIFIED", "id": i1["id"], "result": "ok"},
            {"op": "FAILED", "id": i2["id"], "result": "bad"},
            {"op": "ANGLE", "text": "new angle"},
        ]
        applied, rejected = debate.apply_moves(
            board,
            moves,
            persona="claude",
            role="supervisor",
            turn=board["turn"],
            is_supervisor=True,
            author="claude",
            limit=None,
        )
        assert rejected == []
        assert len(applied) == 3
        ideas = {i["id"]: i for i in board["ideas"]}
        assert ideas[i1["id"]]["status"] == "verified"
        assert ideas[i1["id"]]["result"] == "ok"
        assert ideas[i2["id"]]["status"] == "dropped"
        assert ideas[i2["id"]]["reason"] == "check failed: bad"
        assert "new angle" in board["angle_notes"]
    finally:
        similarity.embed = old_embed


def test_close() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        path, board = base_board(tmp_path)
        add_idea(board, title="chosen", author="A")
        add_idea(board, title="other", author="B")
        debate.save_board(board, path)
        dataset = tmp_path / "ideas.jsonl"
        args = argparse.Namespace(board=str(path), chosen="I1", dataset=str(dataset))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            debate.cmd_close(args)
        lines = dataset.read_text(encoding="utf-8").strip().splitlines()
        assert len(lines) == 2
        data = [json.loads(line) for line in lines]
        assert data[0]["chosen"] is True
        assert data[1]["chosen"] is False
        assert f"2 ideas appended to {dataset}" in out.getvalue()


def test_persona_endpoint() -> None:
    calls: list[tuple[str, dict, dict]] = []

    def fake_get_json(url: str, body=None, timeout: int = 5, headers=None):
        calls.append((url, body, dict(headers) if headers else {}))
        return {"choices": [{"message": {"content": "```json\n[]\n```"}}]}

    old_get_json = debate.get_json
    debate.get_json = fake_get_json
    old_env = os.environ.get("SPARRING_TEST_KEY")
    os.environ["SPARRING_TEST_KEY"] = "k"
    try:
        persona_cfg = {
            "name": "A",
            "angle": "x",
            "url": "https://h",
            "model": "m",
            "api_key_env": "SPARRING_TEST_KEY",
            "effort": "",
            "max_tokens": 1234,
        }
        result = debate.call_llm("test prompt", "medium", persona_cfg)
        assert "json" in result
        url, body, headers = calls[0]
        assert url == "https://h/v1/chat/completions"
        assert body["model"] == "m"
        assert body["max_tokens"] == 1234
        assert "reasoning_effort" not in body
        assert headers["Authorization"] == "Bearer k"

        # url without model raises ValueError
        try:
            debate.call_llm("test", "medium", {"url": "https://h", "api_key_env": "SPARRING_TEST_KEY"})
            assert False, "expected ValueError"
        except ValueError:
            pass
    finally:
        debate.get_json = old_get_json
        if old_env is None:
            del os.environ["SPARRING_TEST_KEY"]
        else:
            os.environ["SPARRING_TEST_KEY"] = old_env


def test_self_turn() -> None:
    old_embed = similarity.embed
    similarity.embed = make_fake_embed()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            board = {
                "goal": "g",
                "axis": "a",
                "constraints": "c",
                "context": "x",
                "personas": [
                    {"name": "A", "angle": "x", "model": "self"},
                    {"name": "B", "angle": "y"},
                ],
                "ideas": [],
                "turn": 0,
                "next_id": 1,
                "vectors": {},
                "angle_notes": [],
            }
            path = tmp_path / "board.json"
            path.write_text(json.dumps(board), encoding="utf-8")

            # cmd_run on turn 0: A is proposer, self -> print and stop
            args = argparse.Namespace(board=str(path), turns=4, effort="low", sim=0.86, budget=16)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                debate.cmd_run(args)
            text = out.getvalue()
            assert "A/proposer: your turn" in text
            assert "stop: self-turn" in text
            saved = json.loads(path.read_text(encoding="utf-8"))
            assert saved["turn"] == 0

            # cmd_apply --as A with a valid ADD move
            moves_file = tmp_path / "moves.json"
            moves_file.write_text(
                json.dumps([{"op": "ADD", "title": "t", "gain": "g", "verify": "test", "breaks": "b"}]),
                encoding="utf-8",
            )
            args2 = argparse.Namespace(board=str(path), moves_file=str(moves_file), as_="A", sim=0.86)
            out2 = io.StringIO()
            with contextlib.redirect_stdout(out2):
                debate.cmd_apply(args2)
            saved = json.loads(path.read_text(encoding="utf-8"))
            assert saved["turn"] == 1
            assert saved["ideas"][0]["author"] == "A"

            # cmd_apply --as A again: it is B's turn (turn=1 -> schedule(1)=("B","critic"))
            args3 = argparse.Namespace(board=str(path), moves_file=str(moves_file), as_="A", sim=0.86)
            out3 = io.StringIO()
            with contextlib.redirect_stdout(out3):
                try:
                    debate.cmd_apply(args3)
                    assert False, "expected SystemExit"
                except SystemExit as e:
                    assert e.code == 2
            saved = json.loads(path.read_text(encoding="utf-8"))
            assert saved["turn"] == 1
            assert len(saved["ideas"]) == 1

            # --as claude does not bump the turn
            moves_file2 = tmp_path / "moves2.json"
            moves_file2.write_text(json.dumps([{"op": "ANGLE", "text": "hello"}]), encoding="utf-8")
            args4 = argparse.Namespace(board=str(path), moves_file=str(moves_file2), as_="claude", sim=0.86)
            out4 = io.StringIO()
            with contextlib.redirect_stdout(out4):
                debate.cmd_apply(args4)
            saved = json.loads(path.read_text(encoding="utf-8"))
            assert saved["turn"] == 1
    finally:
        similarity.embed = old_embed


def test_rejected_feedback() -> None:
    old_embed = similarity.embed
    old_llm = debate.call_llm
    similarity.embed = make_fake_embed()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            path, _ = base_board(tmp_path)

            long_title = " ".join(["x"] * 41)

            def fake_llm(prompt: str, effort: str, persona_cfg: dict | None = None) -> str:
                return f'```json\n[{{"op":"ADD","title":"{long_title}","gain":"g","verify":"test","breaks":"b"}}]```'

            debate.call_llm = fake_llm
            args = argparse.Namespace(board=str(path), turns=1, effort="low", sim=0.86, budget=16)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                debate.cmd_run(args)

            saved = json.loads(path.read_text(encoding="utf-8"))
            assert "last_rejected" in saved
            assert saved["last_rejected"]["A/proposer"]
            rejection = saved["last_rejected"]["A/proposer"][0]
            assert "too long" in rejection

            # build_prompt for A contains the rejection string
            prompt_a = debate.build_prompt(saved, "A", "proposer")
            assert rejection in prompt_a

            # the critic turn of the same persona does not see (or overwrite) the proposer's rejections
            assert rejection not in debate.build_prompt(saved, "A", "critic")

            # build_prompt for B contains "none" under the rejected header
            prompt_b = debate.build_prompt(saved, "B", "proposer")
            idx = prompt_b.find("## Your moves rejected last turn")
            assert idx != -1
            after = prompt_b[idx:]
            assert "none" in after
    finally:
        similarity.embed = old_embed
        debate.call_llm = old_llm


def test_session_fixes() -> None:
    """Fixes from the first two-model session: relative duplicate threshold, MERGE exempt,
    attacks on verified ideas, check results and ownership shown to the personas."""
    old_embed = similarity.embed
    try:
        board = json.loads(json.dumps({"ideas": [], "next_id": 1, "vectors": {}, "angle_notes": []}))
        unit = lambda v: [x / sum(y * y for y in v) ** 0.5 for x in v]
        # homogeneous board (one domain): three ideas at cosine 0.86 from each other
        for vec in (unit([1, .4, 0, 0, 0]), unit([1, 0, .4, 0, 0]), unit([1, 0, 0, .4, 0])):
            add_idea(board)
            board["vectors"][f"I{board['next_id'] - 1}"] = vec
        thr = debate.dup_threshold(board, 0.86)
        assert thr > 0.86, thr
        # a new idea at 0.92 from I1 passes on this board, it would have been rejected with the fixed 0.86
        similarity.embed = lambda texts: [unit([1, .15, 0, 0, .35])]
        ok, reason, _ = debate.apply_move(board, {"op": "ADD", "title": "t", "gain": "g", "verify": "v 1", "breaks": "none"},
                                          persona="B", role="proposer", turn=1)
        assert ok, reason
        # a near-copy is still rejected, and the message points to MERGE
        similarity.embed = lambda texts: [unit([1, .4, 0, 0, 0])]
        ok, reason, _ = debate.apply_move(board, {"op": "ADD", "title": "t2", "gain": "g", "verify": "v 1", "breaks": "none"},
                                          persona="B", role="proposer", turn=1)
        assert not ok and "MERGE" in reason, reason
        # MERGE is a synthesis: never duplicate-checked; one id (the partner's idea) is enough
        ok, reason, _ = debate.apply_move(board, {"op": "MERGE", "ids": ["I1"], "title": "m", "gain": "g", "verify": "v 1", "breaks": "none"},
                                          persona="B", role="proposer", turn=1)
        assert ok, reason
        # a verified idea of the partner can be attacked
        board["ideas"][1]["status"] = "verified"
        board["ideas"][1]["result"] = "43 ms"
        ok, reason, _ = debate.apply_move(board, {"op": "ATTACK", "id": "I2", "text": "isolation not proven by a timing"},
                                          persona="B", role="critic", turn=2)
        assert ok, reason
        assert board["ideas"][1]["status"] == "attacked"
        board["goal"] = board["axis"] = board["constraints"] = board["context"] = "x"
        board["personas"] = [{"name": "A", "angle": "a"}, {"name": "B", "angle": "b"}]
        prompt = debate.build_prompt(board, "A", "proposer")
        assert "check result: 43 ms" in prompt
        assert "Your ideas: I1, I2, I3" in prompt or "Your ideas: I2, I3" in prompt, prompt[-400:]
        # diversity warning is relative to the first measure, not absolute
        live = [board["vectors"][i["id"]] for i in board["ideas"] if i["status"] != "dropped" and board["vectors"].get(i["id"])]
        board["diversity_start"] = similarity.diversity(live)  # low from the start: no warning
        assert not any("warning" in l for l in debate.summary_lines(board))
        board["diversity_start"] = 1.0  # a real fall: warning
        assert any("diversity fell" in l for l in debate.summary_lines(board))
    finally:
        similarity.embed = old_embed


if __name__ == "__main__":
    test_schedule()
    test_parse_moves()
    test_validation()
    test_duplicate_and_merge()
    test_run_stalled()
    test_breaks_normalised()
    test_apply_supervisor_moves()
    test_close()
    test_persona_endpoint()
    test_self_turn()
    test_rejected_feedback()
    test_session_fixes()
    print("ok")
