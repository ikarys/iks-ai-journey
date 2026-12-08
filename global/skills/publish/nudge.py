"""Weekly publish nudge: collect git commits, ask local LLM for angles, post to Discord.

Usage:
    python3 nudge.py                # real run
    python3 nudge.py --dry-run      # print instead of sending
    python3 nudge.py --self-test    # internal assertions
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import date
from pathlib import Path

HOME_DIR: Path = Path(os.environ.get("PUBLISH_HOME", "~/.agents/publish")).expanduser()
WORKSPACE: Path = Path(os.environ.get("PUBLISH_WORKSPACE", "~/workspace")).expanduser()
ASK_LOCAL: Path = Path(__file__).resolve().parent.parent / "rethink" / "ask_local.py"

PROMPT_HEAD: str = """You are a publishing coach for a solo developer who ships a lot and never publishes.
From this week's commits, propose exactly 3 publication angles, best first.
An angle is worth posting only when a stranger can see or try something: a demo, a measured result, a failure and what it taught, a reproducible how-to. A changelog or a feature list is NOT an angle.
Prefer the focus projects named in the positioning section when there is one; another project can be a story only if a stranger would care.
Only name channels listed in the positioning section; if none is listed, name none.
Copy commit hashes exactly as given.
For each angle: a title (max 12 words), the repo, the commit hashes it rests on, who would care, the proof needed (screenshot, number, GIF), one sentence on why now.
Label these fields exactly: Dépôt, Commits, Pour qui, Preuve, Pourquoi maintenant.
End with one line: which angle you recommend and why.
Write in French, plain text with short markdown, no tables, no hype, under 1800 characters in total."""


def collect() -> str:
    """Gather the last 7 days of commits from all repos under WORKSPACE."""
    author = subprocess.run(
        ["git", "config", "--global", "user.email"],
        capture_output=True,
        text=True,
    ).stdout.strip()
    parts: list[str] = []
    for entry in sorted(WORKSPACE.iterdir()):
        if not entry.is_dir() or not (entry / ".git").exists():
            continue
        result = subprocess.run(
            [
                "git", "-C", str(entry), "log", "--all",
                "--since=7.days", "--no-merges",
                f"--author={author}", "--pretty=%h %s",
            ],
            capture_output=True,
            text=True,
        )
        lines = result.stdout.strip().splitlines()[:40]
        if not lines:
            continue
        parts.append(f"## {entry.name}\n" + "\n".join(lines))
    return "\n\n".join(parts)


def build_prompt(commits: str) -> str:
    """Assemble the full prompt from PROMPT_HEAD, positioning, history, and commits."""
    parts: list[str] = [PROMPT_HEAD]
    log_path = HOME_DIR / "log.md"
    if log_path.exists() and log_path.stat().st_size > 0:
        parts.append("POSITIONING AND CHANNELS (log.md):\n" + log_path.read_text())
    nudges_path = HOME_DIR / "nudges.md"
    if nudges_path.exists() and nudges_path.stat().st_size > 0:
        tail = nudges_path.read_text().splitlines()[-60:]
        parts.append("ANGLES ALREADY PROPOSED (do not repeat):\n" + "\n".join(tail))
    parts.append("COMMITS (last 7 days):\n" + commits)
    return "\n\n".join(parts)


def ask(prompt: str) -> str | None:
    """Call the local LLM helper; return its answer text or None on failure."""
    with tempfile.TemporaryDirectory() as td:
        out_file = Path(td) / "out.txt"
        try:
            proc = subprocess.run(
                [sys.executable, str(ASK_LOCAL), "--effort", "medium", "-", str(out_file)],
                input=prompt,
                capture_output=True,
                text=True,
                timeout=1800,
            )
        except subprocess.TimeoutExpired:
            return None
        if proc.returncode != 0:
            return None
        content = out_file.read_text().strip()
        return content if content else None


def chunks(text: str, limit: int = 1900) -> list[str]:
    """Split text into chunks of at most *limit* chars on line boundaries."""
    lines = text.splitlines(keepends=True)
    result: list[str] = []
    current = ""
    for line in lines:
        if len(line) > limit:
            if current:
                result.append(current)
                current = ""
            for i in range(0, len(line), limit):
                result.append(line[i:i + limit])
        elif len(current) + len(line) > limit:
            if current:
                result.append(current)
            current = line
        else:
            current += line
    if current:
        result.append(current)
    return result


def send(text: str) -> None:
    """Send each chunk to Discord: the webhook file if present, else a bot via discord-cmd."""
    webhook_file = HOME_DIR / "webhook"
    if webhook_file.exists():
        url = webhook_file.read_text().splitlines()[0].strip()
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "publish-nudge/1",
        }
    else:
        cmd = (HOME_DIR / "discord-cmd").read_text().strip()
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30, check=True)
        token, channel_id = result.stdout.strip().splitlines()
        url = f"https://discord.com/api/v10/channels/{channel_id}/messages"
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "DiscordBot (publish-nudge, 1)",
            "Authorization": f"Bot {token}",
        }
    for chunk in chunks(text):
        data = json.dumps({"content": chunk}).encode()
        req = urllib.request.Request(
            url,
            data=data,
            headers=headers,
            method="POST",
        )
        urllib.request.urlopen(req, timeout=20)
        time.sleep(1)


def main() -> None:
    """Collect commits, ask the LLM, and deliver the weekly nudge."""
    dry = "--dry-run" in sys.argv
    commits = collect()
    if not commits:
        message = "Publication : aucun commit de toi cette semaine. Rien à proposer."
    else:
        answer = ask(build_prompt(commits))
        if answer is None:
            lines = commits.splitlines()
            n = sum(1 for l in lines if l and not l.startswith("## "))
            r = sum(1 for l in lines if l.startswith("## "))
            message = (
                f"Publication : LLM local injoignable, pas d'angles cette semaine. "
                f"{n} commits sur {r} dépôts. Lance /publish pour choisir à la main."
            )
        else:
            message = (
                "**Publication de la semaine : trois angles**\n\n"
                + answer
                + "\n\nPour rédiger : ouvre une session et lance `/publish`."
            )
            if not dry:
                HOME_DIR.mkdir(parents=True, exist_ok=True)
                block = f"## {date.today().isoformat()}\n{answer}\n\n"
                with open(HOME_DIR / "nudges.md", "a") as f:
                    f.write(block)
    if dry:
        print(message)
    else:
        send(message)


def _self_test() -> None:
    """Internal assertions on chunks(); prints 'ok' on success."""
    assert chunks("hi") == ["hi"]
    text = "\n".join("x" * 100 for _ in range(50))
    cs = chunks(text)
    assert all(len(c) <= 1900 for c in cs)
    assert "".join(cs).replace("\n", "") == text.replace("\n", "")
    assert len(chunks("a" * 5000)) == 3
    print("ok")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        _self_test()
    else:
        main()
