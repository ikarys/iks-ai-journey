#!/usr/bin/env python3
"""Tests for scripts/install.py.

Run with: python3 scripts/test_install.py

Each test builds a FAKE repo and a FAKE HOME inside a temporary directory and
patches the environment so the installer never touches the real home directory
or the network beyond 127.0.0.1:9 (a closed port).
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_TEST_FILE = Path(__file__).resolve()
_SPEC = importlib.util.spec_from_file_location("install_mod", _TEST_FILE.parent / "install.py")
assert _SPEC is not None and _SPEC.loader is not None
install = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(install)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class InstallTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        base = Path(self._tmp.name).resolve()
        self.repo = base / "repo"
        self.home = base / "home"
        self.home.mkdir(parents=True)

        _write(self.repo / "global" / "AGENTS.md", "GLOBAL AGENTS BODY\n")
        _write(self.repo / "global" / "skills" / "s1" / "SKILL.md", "SKILL S1\n")
        _write(self.repo / "global" / "commands" / "c1.md", "COMMAND C1\n")
        _write(self.repo / "global" / "agents" / "a1.md", "AGENT A1\n")
        _write(
            self.repo / ".claude" / "settings.json",
            json.dumps({"permissions": {"deny": ["Read(.env)"]}}) + "\n",
        )

        env = {
            "HOME": str(self.home),
            "FENNEC_URL": "http://127.0.0.1:9",
            "CLAUDE_CONFIG_DIR": "",
            "CODEX_HOME": "",
            "XDG_CONFIG_HOME": "",
            "PI_CODING_AGENT_DIR": "",
        }
        patcher = mock.patch.dict(os.environ, env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_install(self, *args: str) -> int:
        with contextlib.redirect_stdout(io.StringIO()):
            return install.main(list(args), repo=self.repo)

    def test_claude_install(self) -> None:
        self.assertEqual(self.run_install("claude"), 0)

        claude_md = self.home / ".claude" / "CLAUDE.md"
        self.assertTrue(claude_md.is_file())
        self.assertIn(f"@{self.repo}/global/AGENTS.md", claude_md.read_text())

        for rel, target in (
            (".claude/skills/s1", self.repo / "global" / "skills" / "s1"),
            (".claude/commands/c1.md", self.repo / "global" / "commands" / "c1.md"),
            (".claude/agents/a1.md", self.repo / "global" / "agents" / "a1.md"),
        ):
            dst = self.home / rel
            self.assertTrue(dst.is_symlink(), f"{rel} should be a symlink")
            self.assertEqual(Path(os.readlink(dst)), target)

        settings = json.loads((self.home / ".claude" / "settings.json").read_text())
        self.assertIn("Read(.env)", settings["permissions"]["deny"])

    def test_claude_settings_merge_keeps_existing(self) -> None:
        existing = {
            "theme": "dark",
            "permissions": {"deny": ["Bash(rm:*)"], "allow": ["Read(*)"]},
        }
        _write(self.home / ".claude" / "settings.json", json.dumps(existing, indent=2) + "\n")

        self.assertEqual(self.run_install("claude"), 0)

        data = json.loads((self.home / ".claude" / "settings.json").read_text())
        self.assertEqual(data["theme"], "dark")
        self.assertEqual(data["permissions"]["allow"], ["Read(*)"])
        self.assertEqual(data["permissions"]["deny"], ["Bash(rm:*)", "Read(.env)"])

    def test_idempotence(self) -> None:
        self.assertEqual(self.run_install("claude"), 0)

        watched = [
            self.home / ".claude" / "CLAUDE.md",
            self.home / ".claude" / "settings.json",
            self.home / ".claude" / "agents" / "a1.md",
        ]
        before = {p: p.stat().st_mtime_ns for p in watched}
        backups_before = sorted((self.home / "backups").glob("*")) if (self.home / "backups").exists() else []

        self.assertEqual(self.run_install("claude"), 0)

        after = {p: p.stat().st_mtime_ns for p in watched}
        self.assertEqual(before, after)
        backups_after = sorted((self.home / "backups").glob("*")) if (self.home / "backups").exists() else []
        self.assertEqual(backups_before, backups_after)
        self.assertFalse((self.home / "backups").exists())

    def test_real_file_moved_to_backup(self) -> None:
        _write(self.home / ".claude" / "agents" / "a1.md", "USER DATA\n")

        self.assertEqual(self.run_install("claude"), 0)

        dst = self.home / ".claude" / "agents" / "a1.md"
        self.assertTrue(dst.is_symlink())
        self.assertEqual(Path(os.readlink(dst)), self.repo / "global" / "agents" / "a1.md")

        backup_root = self.home / "backups"
        self.assertTrue(backup_root.is_dir())
        moved = list(backup_root.glob("*/.claude/agents/a1.md"))
        self.assertEqual(len(moved), 1)
        self.assertEqual(moved[0].read_text(), "USER DATA\n")

    def test_foreign_entry_untouched(self) -> None:
        foreign = self.home / ".claude" / "skills" / "other"
        _write(foreign / "SKILL.md", "FOREIGN\n")

        self.assertEqual(self.run_install("claude"), 0)

        self.assertTrue(foreign.is_dir())
        self.assertFalse(foreign.is_symlink())
        self.assertEqual((foreign / "SKILL.md").read_text(), "FOREIGN\n")
        self.assertTrue((self.home / ".claude" / "skills" / "s1").is_symlink())

    def test_prune_removes_dangling_repo_link(self) -> None:
        commands = self.home / ".claude" / "commands"
        commands.mkdir(parents=True)
        gone = commands / "gone.md"
        gone.symlink_to(self.repo / "global" / "commands" / "gone.md")

        self.assertEqual(self.run_install("claude"), 0)

        self.assertFalse(gone.exists())
        self.assertFalse(gone.is_symlink())
        self.assertTrue((commands / "c1.md").is_symlink())

    def test_whole_dir_link_never_moves_repo_files(self) -> None:
        skills = self.home / ".claude" / "skills"
        skills.parent.mkdir(parents=True)
        skills.symlink_to(self.repo / "global" / "skills")
        self.assertEqual(self.run_install("claude"), 0)
        self.assertTrue((self.repo / "global" / "skills" / "s1" / "SKILL.md").is_file())
        self.assertFalse(skills.is_symlink())
        self.assertTrue((skills / "s1").is_symlink())

    def test_codex_and_opencode(self) -> None:
        self.assertEqual(self.run_install("codex", "opencode"), 0)

        for rel in (".codex/AGENTS.md", ".config/opencode/AGENTS.md"):
            path = self.home / rel
            self.assertTrue(path.is_file(), f"{rel} missing")
            text = path.read_text()
            self.assertIn("GLOBAL AGENTS BODY", text)
            self.assertIn(f"{self.repo}/global/.", text)

        self.assertEqual(
            Path(os.readlink(self.home / ".codex" / "prompts" / "c1.md")),
            self.repo / "global" / "commands" / "c1.md",
        )
        self.assertEqual(
            Path(os.readlink(self.home / ".config" / "opencode" / "commands" / "c1.md")),
            self.repo / "global" / "commands" / "c1.md",
        )
        self.assertEqual(
            Path(os.readlink(self.home / ".agents" / "skills" / "s1")),
            self.repo / "global" / "skills" / "s1",
        )

    def test_pi_registers_dirs_once(self) -> None:
        _write(self.home / ".pi" / "agent" / "settings.json", json.dumps({"theme": "x", "skills": ["/other"]}))
        self.assertEqual(self.run_install("pi"), 0)
        self.assertEqual(self.run_install("pi"), 0)
        data = json.loads((self.home / ".pi" / "agent" / "settings.json").read_text())
        self.assertEqual(data["theme"], "x")
        self.assertEqual(data["skills"], ["/other", str(self.repo / "global" / "skills")])
        self.assertEqual(data["prompts"], [str(self.repo / "global" / "commands")])
        self.assertIn("GLOBAL AGENTS BODY", (self.home / ".pi" / "agent" / "AGENTS.md").read_text())

    def test_fennec_closed_port(self) -> None:
        self.assertEqual(self.run_install("fennec"), 0)
        self.assertEqual(
            Path(os.readlink(self.home / ".agents" / "skills" / "s1")),
            self.repo / "global" / "skills" / "s1",
        )

    def test_dry_run_creates_nothing(self) -> None:
        self.assertEqual(self.run_install("--dry-run", "claude"), 0)

        self.assertFalse((self.home / ".claude").exists())
        self.assertFalse((self.home / "backups").exists())
        self.assertEqual(list(self.home.iterdir()), [])

    def test_unknown_tool(self) -> None:
        self.assertEqual(self.run_install("nope"), 2)

    def test_personal_md_included(self) -> None:
        _write(self.repo / "global" / "PERSONAL.md", "PERSONAL BODY\n")

        self.assertEqual(self.run_install("codex"), 0)

        text = (self.home / ".codex" / "AGENTS.md").read_text()
        self.assertIn("PERSONAL BODY", text)
        self.assertIn("GLOBAL AGENTS BODY", text)


if __name__ == "__main__":
    unittest.main()
