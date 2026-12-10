#!/usr/bin/env python3
"""Deterministic metrics for code-audit, written as one JSON file.

Measures file sizes (god-file candidates), catch-all file names, duplication
(jscpd via npx, when available) and function complexity (lizard, when
installed). Missing tools are reported as skipped, never installed.

Usage: measure.py ROOT [--out DIR] [--since REF] [--code-max N] [--style-max N]
  --since REF   only files changed between REF and HEAD (diff mode)
"""
import argparse
import csv
import io
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

CODE_EXT = {".rs", ".ts", ".js", ".py", ".go", ".java", ".kt", ".cs", ".php", ".rb", ".cpp", ".c", ".h"}
STYLE_EXT = {".css", ".scss", ".sass", ".less", ".tsx", ".jsx", ".vue", ".svelte"}
SKIP_DIRS = re.compile(r"(^|/)(node_modules|target|dist|build|vendor|\.venv|__pycache__|tests?|__tests__)/")
TEST_FILE = re.compile(r"(^|/)(test_[^/]*|[^/]*_test\.[a-z]+|tests\.rs)$|\.(test|spec)\.")
CATCH_ALL = re.compile(r"(^|/)(utils?|helpers?|misc|common|stuff)(/|\.)", re.I)
JSCPD = "jscpd@5.4.3"
CCN_MAX = 15


def kind(path: str) -> str | None:
    """'code', 'style' (styles and UI components) or None for files not measured."""
    if SKIP_DIRS.search(path) or TEST_FILE.search(path):
        return None
    ext = Path(path).suffix.lower()
    return "style" if ext in STYLE_EXT else "code" if ext in CODE_EXT else None


def oversized(sizes: dict[str, int], code_max: int, style_max: int) -> list[dict]:
    """Files above their threshold, biggest first."""
    limit = {"code": code_max, "style": style_max}
    hits = [{"file": f, "lines": n, "kind": kind(f), "max": limit[kind(f)]}
            for f, n in sizes.items() if n > limit[kind(f)]]
    return sorted(hits, key=lambda h: -h["lines"])


def catch_all(paths: list[str]) -> list[str]:
    return [p for p in paths if CATCH_ALL.search(p)]


def parse_jscpd(report: dict, files: list[str] = (), top: int = 10) -> dict:
    """jscpd names are relative to the scanned dir; map them back to repo paths."""
    def full(name: str) -> str:
        return next((f for f in files if f == name or f.endswith("/" + name)), name)
    total = report.get("statistics", {}).get("total", {})
    clones = sorted(report.get("duplicates", []), key=lambda d: -d.get("lines", 0))[:top]
    return {
        "percentage": total.get("percentage"),
        "duplicated_lines": total.get("duplicatedLines"),
        "clones": [{"lines": c.get("lines"),
                    "a": f"{full(c['firstFile']['name'])}:{c['firstFile'].get('start')}",
                    "b": f"{full(c['secondFile']['name'])}:{c['secondFile'].get('start')}"}
                   for c in clones if "firstFile" in c and "secondFile" in c],
    }


def parse_lizard_csv(text: str, ccn_max: int = CCN_MAX, top: int = 20) -> list[dict]:
    """lizard --csv rows: nloc, ccn, tokens, params, length, location, file, function, ..."""
    rows = []
    for r in csv.reader(io.StringIO(text)):
        if len(r) < 8 or not r[1].isdigit():
            continue
        if int(r[1]) > ccn_max:
            rows.append({"function": r[7], "file": r[6], "ccn": int(r[1]), "nloc": int(r[0])})
    return sorted(rows, key=lambda x: -x["ccn"])[:top]


def git_files(root: Path, since: str | None) -> list[str]:
    cmd = ["git", "-C", str(root)] + (["diff", "--name-only", "--diff-filter=d", f"{since}...HEAD"]
                                       if since else ["ls-files"])
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.split()


def run_jscpd(root: Path, files: list[str], out: Path) -> dict:
    if not shutil.which("npx"):
        return {"skipped": "npx not found"}
    dirs = sorted({f.split("/")[0] for f in files}) or ["."]
    cmd = ["npx", "--yes", JSCPD, "--silent", "--min-lines", "8", "--reporters", "json",
           "--output", str(out / "jscpd"),
           "--ignore", "**/node_modules/**,**/target/**,**/dist/**,**/build/**,**/*.lock,**/*.test.*", *dirs]
    subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=600)
    report = out / "jscpd" / "jscpd-report.json"
    if not report.exists():
        return {"skipped": "jscpd produced no report"}
    return parse_jscpd(json.loads(report.read_text()), files)


def run_lizard(root: Path, files: list[str]) -> list[dict] | dict:
    if not shutil.which("lizard"):
        return {"skipped": "lizard not installed"}
    res = subprocess.run(["lizard", "--csv", *files], cwd=root, capture_output=True, text=True, timeout=600)
    return parse_lizard_csv(res.stdout)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--since")
    ap.add_argument("--code-max", type=int, default=400)
    ap.add_argument("--style-max", type=int, default=300)
    a = ap.parse_args()
    root = a.root.resolve()
    out = a.out or Path("/tmp") / f"code-audit-{root.name}"
    out.mkdir(parents=True, exist_ok=True)

    paths = git_files(root, a.since)
    measured = [p for p in paths if kind(p) and (root / p).is_file()]
    sizes = {p: sum(1 for _ in (root / p).open(errors="ignore")) for p in measured}
    result = {
        "root": str(root),
        "since": a.since,
        "files_measured": len(measured),
        "largest": sorted(({"file": f, "lines": n} for f, n in sizes.items()), key=lambda h: -h["lines"])[:30],
        "oversized": oversized(sizes, a.code_max, a.style_max),
        "catch_all": catch_all(paths),
        "duplication": run_jscpd(root, measured, out) if measured else {"skipped": "no files"},
        "complexity": run_lizard(root, measured) if measured else {"skipped": "no files"},
    }
    (out / "metrics.json").write_text(json.dumps(result, indent=2))
    print(out / "metrics.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
