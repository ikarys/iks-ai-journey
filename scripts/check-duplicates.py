#!/usr/bin/env python3
"""Fail when the same rule sentence appears in two guidance files.

One rule lives in one place. Sentences are compared after normalization
(markdown stripped, lowercased, whitespace collapsed); short fragments are
ignored. Only tracked files are read (local copies such as PERSONAL.md are
not). Skills and agents are excluded: they are self-contained.

Usage: check-duplicates.py [ROOT]   (default: repository root)
"""
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

MIN_WORDS = 6
GLOBS = ["AGENTS.md", "global/*.md", "global/procedures/*.md",
         "global/rules/*.md", "global/commands/*.md"]


def sentences(text: str):
    text = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S)  # frontmatter
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"[`*_#>|]|^\s*[-\d.]+\s", " ", text, flags=re.M)
    for raw in re.split(r"(?<=[.;:!?])\s+|\n\s*\n", text):
        norm = " ".join(raw.lower().split()).strip(" .;:")
        if len(norm.split()) >= MIN_WORDS:
            yield norm


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent.parent)
    tracked = set(subprocess.run(["git", "-C", str(root), "ls-files"], capture_output=True,
                                 text=True, check=True).stdout.split())
    seen = defaultdict(set)
    for pattern in GLOBS:
        for path in root.glob(pattern):
            if str(path.relative_to(root)) not in tracked:
                continue
            for s in sentences(path.read_text()):
                seen[s].add(str(path.relative_to(root)))
    dups = {s: f for s, f in seen.items() if len(f) > 1}
    for s, files in sorted(dups.items()):
        print(f"duplicate in {', '.join(sorted(files))}: {s}")
    return 1 if dups else 0


if __name__ == "__main__":
    sys.exit(main())
