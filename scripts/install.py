#!/usr/bin/env python3
"""Install the iks-ai-journey agent config into the AI tools found on this machine.

Usage:
    python3 scripts/install.py [--dry-run] [TOOL ...]

TOOL is one of: claude, codex, opencode, fennec, pi. With no TOOL given, every
detected tool is installed (detected via `shutil.which(<binary>)` or an
existing tool home directory).

The installer is idempotent and never deletes user data: anything real that is
in the way is moved into a timestamped backup directory under
~/backups/agent-config-install-<YYYYmmdd-HHMMSS>/.

Python 3.12 standard library only.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent

TOOLS = ("claude", "codex", "opencode", "fennec", "pi")
BINARIES = {
    "claude": "claude",
    "codex": "codex",
    "opencode": "opencode",
    "fennec": "fennec",
    "pi": "pi",
}

DRY_RUN = False
_BACKUP_ROOT: Path | None = None


# ---------------------------------------------------------------------------
# paths
# ---------------------------------------------------------------------------


def claude_home() -> Path:
    """Claude Code home: $CLAUDE_CONFIG_DIR or ~/.claude."""
    env = os.environ.get("CLAUDE_CONFIG_DIR")
    if env:
        return Path(env)
    return Path.home() / ".claude"


def codex_home() -> Path:
    """Codex home: $CODEX_HOME or ~/.codex."""
    env = os.environ.get("CODEX_HOME")
    if env:
        return Path(env)
    return Path.home() / ".codex"


def opencode_home() -> Path:
    """opencode home: $XDG_CONFIG_HOME/opencode or ~/.config/opencode."""
    env = os.environ.get("XDG_CONFIG_HOME")
    if env:
        return Path(env) / "opencode"
    return Path.home() / ".config" / "opencode"


def fennec_home() -> Path:
    """Fennec home: ~/.config/fennec."""
    return Path.home() / ".config" / "fennec"


def pi_home() -> Path:
    """pi home: $PI_CODING_AGENT_DIR or ~/.pi/agent."""
    env = os.environ.get("PI_CODING_AGENT_DIR")
    if env:
        return Path(env)
    return Path.home() / ".pi" / "agent"


def shared_skills_dir() -> Path:
    """Shared skills dir read by codex, opencode and fennec."""
    return Path.home() / ".agents" / "skills"


def tool_home(tool: str) -> Path:
    """Home directory of a tool (used for detection)."""
    if tool == "claude":
        return claude_home()
    if tool == "codex":
        return codex_home()
    if tool == "opencode":
        return opencode_home()
    if tool == "pi":
        return pi_home()
    return fennec_home()


def fennec_url() -> str:
    """Fennec URL: $FENNEC_URL, else port from settings.yaml, else 7777."""
    env = os.environ.get("FENNEC_URL")
    if env:
        return env
    port = 7777
    settings = fennec_home() / "settings.yaml"
    if settings.is_file():
        try:
            for line in settings.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line.startswith("port:"):
                    port = int(line.split(":", 1)[1].strip())
                    break
        except (OSError, ValueError):
            pass
    return f"http://127.0.0.1:{port}"


def detected_tools() -> list[str]:
    """Tools detected on this machine."""
    found = []
    for tool in TOOLS:
        if shutil.which(BINARIES[tool]) or tool_home(tool).is_dir():
            found.append(tool)
    return found


# ---------------------------------------------------------------------------
# printing / backup helpers
# ---------------------------------------------------------------------------


def _tilde(path: Path) -> str:
    """Print a path with ~ instead of the home directory."""
    home = Path.home()
    try:
        return "~/" + str(path.relative_to(home))
    except ValueError:
        return str(path)


def _report(dst: Path, past: str, future: str) -> None:
    """Print one change line, in the 'would ...' form while dry-running."""
    print(f"  {future if DRY_RUN else past} {_tilde(dst)}")


def _backup_root() -> Path:
    """Backup root for this run (the directory is created lazily, on demand)."""
    global _BACKUP_ROOT
    if _BACKUP_ROOT is None:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        _BACKUP_ROOT = Path.home() / "backups" / f"agent-config-install-{stamp}"
    return _BACKUP_ROOT


def _backup_dest(path: Path) -> Path:
    """Where `path` is stored under the backup root (relative to HOME)."""
    home = Path.home()
    try:
        rel = path.relative_to(home)
    except ValueError:
        rel = Path(str(path).lstrip("/"))
    return _backup_root() / rel


def _unique_dest(dest: Path) -> Path:
    """Avoid clobbering an existing backup path."""
    if not dest.exists():
        return dest
    n = 1
    while True:
        candidate = dest.with_name(f"{dest.name}.{n}")
        if not candidate.exists():
            return candidate
        n += 1


def _move_to_backup(path: Path) -> None:
    """Move a real path into the backup root, printing the move."""
    dest = _unique_dest(_backup_dest(path))
    if not DRY_RUN:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(path), str(dest))
    _report(path, "backed up", "would back up")
    print(f"           -> {_tilde(dest)}")


# ---------------------------------------------------------------------------
# primitives
# ---------------------------------------------------------------------------


def link(dst: Path, src: Path) -> None:
    """Make dst a symlink to absolute src.

    - dst already a symlink to src: nothing.
    - dst any other symlink: replaced (a symlink is not data, no backup).
    - dst a real file or directory: moved to the backup, then linked.
    """
    src_abs = Path(os.path.abspath(src))
    if dst.is_symlink():
        if os.readlink(dst) == str(src_abs):
            return
        if not DRY_RUN:
            dst.unlink()
        _report(dst, "linked", "would link")
        return
    if dst.exists():
        _move_to_backup(dst)
    if not DRY_RUN:
        dst.parent.mkdir(parents=True, exist_ok=True)
        os.symlink(src_abs, dst)
    _report(dst, "linked", "would link")


def write(dst: Path, text: str) -> None:
    """Write a generated file.

    - same content already there: nothing.
    - a symlink: replaced.
    - a different real file: backed up, then written.
    """
    data = text.encode("utf-8")
    if dst.is_symlink():
        if not DRY_RUN:
            dst.unlink()
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)
        _report(dst, "wrote", "would write")
        return
    if dst.exists():
        if dst.read_bytes() == data:
            return
        _move_to_backup(dst)
    if not DRY_RUN:
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
    _report(dst, "wrote", "would write")


def prune(dir: Path, repo_subdir: Path) -> None:
    """Remove symlinks in dir pointing into repo_subdir whose target is gone."""
    if not dir.is_dir():
        return
    repo_abs = Path(os.path.abspath(repo_subdir))
    for entry in sorted(dir.iterdir()):
        if not entry.is_symlink():
            continue
        target = Path(os.readlink(entry))
        if not target.is_absolute():
            target = entry.parent / target
        if target.is_relative_to(repo_abs) and not target.exists():
            if not DRY_RUN:
                entry.unlink()
            _report(entry, "pruned", "would prune")


# ---------------------------------------------------------------------------
# generated text
# ---------------------------------------------------------------------------


def _header(repo: Path) -> str:
    """Two-line generated header shared by all instruction files."""
    return (
        "<!-- Generated by iks-ai-journey scripts/install.py: do not edit,"
        " re-run `just install`. -->\n"
        "Relative paths in these instructions (PERSONAL.md, TASTE.md,"
        " procedures/, rules/) are relative to\n"
        f"{repo}/global/."
    )


def instructions_text(repo: Path) -> str:
    """Full instructions text: header + AGENTS.md + PERSONAL.md + LOCAL.md."""
    sections = [_header(repo)]
    for path in (
        repo / "global" / "AGENTS.md",
        repo / "global" / "PERSONAL.md",
        repo / "LOCAL.md",
    ):
        if path.is_file():
            content = path.read_text(encoding="utf-8").strip("\n")
            if content:
                sections.append(content)
    return "\n\n".join(sections) + "\n"


def claude_md_text(repo: Path) -> str:
    """CLAUDE.md content: header + @imports of the repo instruction files."""
    imports = "\n".join(
        [
            f"@{repo}/global/AGENTS.md",
            f"@{repo}/global/PERSONAL.md",
            f"@{repo}/LOCAL.md",
        ]
    )
    return _header(repo) + "\n\n" + imports + "\n"


# ---------------------------------------------------------------------------
# per-tool installers
# ---------------------------------------------------------------------------


def _link_entries(src_dir: Path, dst_dir: Path) -> None:
    """Link every entry of src_dir into dst_dir under the same name."""
    if not src_dir.is_dir():
        return
    if dst_dir.is_symlink():
        # A whole-directory link (older installs) would make every entry resolve into the
        # repo itself, and backing it up would move repo files out: replace the link by a dir.
        if not DRY_RUN:
            dst_dir.unlink()
        _report(dst_dir, "unlinked directory", "would unlink directory")
    for entry in sorted(src_dir.iterdir()):
        link(dst_dir / entry.name, entry)


def install_shared_skills(repo: Path) -> None:
    """Link repo skills into the shared ~/.agents/skills dir, then prune."""
    dst = shared_skills_dir()
    _link_entries(repo / "global" / "skills", dst)
    prune(dst, repo / "global" / "skills")


def install_claude(repo: Path) -> None:
    """Install Claude Code config: CLAUDE.md, skills, commands, agents, deny."""
    home = claude_home()
    write(home / "CLAUDE.md", claude_md_text(repo))
    _link_entries(repo / "global" / "skills", home / "skills")
    _link_entries(repo / "global" / "commands", home / "commands")
    _link_entries(repo / "global" / "agents", home / "agents")
    prune(home / "skills", repo / "global" / "skills")
    prune(home / "commands", repo / "global" / "commands")
    prune(home / "agents", repo / "global" / "agents")
    _merge_deny_rules(home / "settings.json", repo / ".claude" / "settings.json")


def install_codex(repo: Path) -> None:
    """Install Codex config: AGENTS.md + prompts."""
    home = codex_home()
    write(home / "AGENTS.md", instructions_text(repo))
    _link_entries(repo / "global" / "commands", home / "prompts")
    prune(home / "prompts", repo / "global" / "commands")


def install_opencode(repo: Path) -> None:
    """Install opencode config: AGENTS.md + commands."""
    home = opencode_home()
    write(home / "AGENTS.md", instructions_text(repo))
    _link_entries(repo / "global" / "commands", home / "commands")
    prune(home / "commands", repo / "global" / "commands")


def install_pi(repo: Path) -> None:
    """Install pi config: AGENTS.md + skills/prompts dirs registered in settings.json."""
    home = pi_home()
    write(home / "AGENTS.md", instructions_text(repo))
    settings = home / "settings.json"
    try:
        data = json.loads(settings.read_text(encoding="utf-8")) if settings.is_file() else {}
    except (OSError, ValueError):
        print(f"  ! {_tilde(settings)} is not valid JSON; leaving it untouched")
        return
    if not isinstance(data, dict):
        print(f"  ! {_tilde(settings)} is not a JSON object; leaving it untouched")
        return
    changed = False
    for field, sub in (("skills", "skills"), ("prompts", "commands")):
        path = str(repo / "global" / sub)
        entries = data.get(field) if isinstance(data.get(field), list) else []
        if path not in entries:
            data[field] = entries + [path]
            changed = True
    if not changed:
        return
    if not DRY_RUN:
        settings.parent.mkdir(parents=True, exist_ok=True)
        settings.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    _report(settings, "wrote", "would write")


def _fennec_get_preferences(url: str) -> dict[str, Any]:
    """GET <url>/api/settings and return the preferences object."""
    with urllib.request.urlopen(f"{url}/api/settings", timeout=3) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    if not isinstance(body, dict):
        raise ValueError("unexpected Fennec settings response")
    preferences = body.get("preferences")
    if not isinstance(preferences, dict):
        return {}
    return preferences


def _fennec_post_preferences(url: str, preferences: dict[str, Any]) -> None:
    """POST the whole preferences object to <url>/api/settings."""
    data = json.dumps(preferences).encode("utf-8")
    request = urllib.request.Request(
        f"{url}/api/settings",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=3) as resp:
        resp.read()


def _backup_fennec_instructions(text: str) -> None:
    """Save the old Fennec global instructions into the backup root."""
    dest = _unique_dest(_backup_root() / "fennec-globalInstructions.md")
    if not DRY_RUN:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")
    _report(dest, "backed up Fennec global instructions", "would back up Fennec global instructions")


def _fennec_warn(url: str) -> None:
    """Print the standard Fennec-unreachable warning."""
    print(
        f"  ! Fennec server not reachable at {url}: set the instructions"
        " later with just install fennec"
    )


def install_fennec(repo: Path) -> None:
    """Install Fennec global instructions over HTTP (skills are shared)."""
    url = fennec_url()
    text = instructions_text(repo)
    try:
        preferences = _fennec_get_preferences(url)
    except (urllib.error.URLError, OSError, ValueError):
        _fennec_warn(url)
        return
    if preferences.get("globalInstructions") == text:
        return
    if DRY_RUN:
        _report(Path(url), "updated Fennec global instructions", "would update Fennec global instructions")
        return
    old = preferences.get("globalInstructions")
    if old:
        _backup_fennec_instructions(str(old))
    preferences["globalInstructions"] = text
    try:
        _fennec_post_preferences(url, preferences)
    except (urllib.error.URLError, OSError, ValueError):
        _fennec_warn(url)
        return
    print("  updated Fennec global instructions")


# ---------------------------------------------------------------------------
# settings.json deny merge
# ---------------------------------------------------------------------------


def _merge_deny_rules(settings_path: Path, repo_settings_path: Path) -> None:
    """Append repo permissions.deny items to the Claude settings file."""
    if not repo_settings_path.is_file():
        return
    try:
        repo_data = json.loads(repo_settings_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    repo_deny: list[Any] = []
    if isinstance(repo_data, dict):
        permissions = repo_data.get("permissions")
        if isinstance(permissions, dict):
            deny = permissions.get("deny")
            if isinstance(deny, list):
                repo_deny = deny

    existing_text = "{}"
    if settings_path.is_file():
        try:
            existing_text = settings_path.read_text(encoding="utf-8")
        except OSError:
            existing_text = "{}"
    try:
        data = json.loads(existing_text)
    except ValueError:
        print(f"  ! {_tilde(settings_path)} is not valid JSON; leaving it untouched")
        return
    if not isinstance(data, dict):
        print(f"  ! {_tilde(settings_path)} is not a JSON object; leaving it untouched")
        return

    permissions = data.get("permissions")
    if not isinstance(permissions, dict):
        permissions = {}
    deny = permissions.get("deny")
    if not isinstance(deny, list):
        deny = []
    added = [item for item in repo_deny if item not in deny]
    if not added:
        return
    deny.extend(added)
    permissions["deny"] = deny
    data["permissions"] = permissions
    new_text = json.dumps(data, indent=2) + "\n"
    if DRY_RUN:
        _report(settings_path, "wrote", "would write")
        return
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    settings_path.write_text(new_text, encoding="utf-8")
    _report(settings_path, "wrote", "would write")


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None, repo: Path | None = None) -> int:
    """CLI entry point. Returns a process exit code."""
    global DRY_RUN, _BACKUP_ROOT
    DRY_RUN = False
    _BACKUP_ROOT = None

    args = list(sys.argv[1:] if argv is None else argv)
    if "--dry-run" in args:
        DRY_RUN = True
        args = [a for a in args if a != "--dry-run"]

    unknown = [a for a in args if a not in TOOLS]
    if unknown:
        print(f"error: unknown tool(s): {', '.join(unknown)}", file=sys.stderr)
        return 2

    repo_path = Path(os.path.abspath(repo)) if repo is not None else REPO
    tools = args if args else detected_tools()

    if {"codex", "opencode", "fennec"} & set(tools):
        install_shared_skills(repo_path)

    for tool in tools:
        if tool == "claude":
            install_claude(repo_path)
        elif tool == "codex":
            install_codex(repo_path)
        elif tool == "opencode":
            install_opencode(repo_path)
        elif tool == "fennec":
            install_fennec(repo_path)
        elif tool == "pi":
            install_pi(repo_path)

    print(f"Done: {', '.join(tools) if tools else '(none detected)'}")
    if _BACKUP_ROOT is not None and _BACKUP_ROOT.exists():
        print(f"Backups in {_tilde(_BACKUP_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
