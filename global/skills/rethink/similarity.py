from __future__ import annotations

import json
import math
import os
import re
import urllib.request

# Embeddings come from an OpenAI-compatible /v1/embeddings server (llama-swap, model harrier-oss-v1-270m).
EMBED_URL = os.environ.get("SPARRING_EMBED_URL", "http://127.0.0.1:9292").rstrip("/")
EMBED_MODEL = os.environ.get("SPARRING_EMBED_MODEL") or "harrier_oss_v1_270m_q8_0"
# harrier separates duplicates from related ideas far better with an instruction prefix
# (calibration, 12 hand-labelled pairs: duplicates 0.81-0.93, related 0.74-0.83 -> threshold 0.86).
EMBED_PREFIX = "Instruct: Retrieve semantically similar text\nQuery: "

_RUNNABLE_WORDS = (
    "run",
    "measure",
    "time",
    "grep",
    "benchmark",
    "count",
    "test",
    "diff",
    "compare",
    "profile",
)
_MECHANISM_PHRASES = (
    "because",
    "by",
    "via",
    "so that",
    "which",
    "thanks to",
    "instead of",
)


def embed(texts: list[str]) -> list[list[float]]:
    """L2-normalised vectors. Raises OSError if the embedding server is unreachable."""
    if not texts:
        return []
    req = urllib.request.Request(
        f"{EMBED_URL}/v1/embeddings",
        json.dumps({"model": EMBED_MODEL, "input": [EMBED_PREFIX + t for t in texts]}).encode(),
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        data = sorted(json.load(r)["data"], key=lambda e: e["index"])
    out: list[list[float]] = []
    for item in data:
        values = [float(x) for x in item["embedding"]]
        norm = math.sqrt(sum(x * x for x in values))
        out.append([x / norm for x in values] if norm > 0 else values)
    return out


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def max_similarity(vec: list[float], others: list[list[float]]) -> tuple[float, int | None]:
    best = 0.0
    best_idx: int | None = None
    for i, other in enumerate(others):
        score = cosine(vec, other)
        if score > best:
            best = score
            best_idx = i
    return best, best_idx


def diversity(vecs: list[list[float]]) -> float:
    n = len(vecs)
    if n < 2:
        return 1.0
    total = 0.0
    count = 0
    for i in range(n):
        for j in range(i + 1, n):
            total += 1.0 - cosine(vecs[i], vecs[j])
            count += 1
    return total / count if count else 1.0


def heuristic_score(idea: dict) -> float:
    verify = str(idea.get("verify", ""))
    gain = str(idea.get("gain", ""))
    title = str(idea.get("title", ""))
    score = 0.0

    verify_low = verify.lower()
    if (
        "`" in verify_low
        or any(ch.isdigit() for ch in verify_low)
        or any(re.search(rf"\b{re.escape(word)}\b", verify_low) for word in _RUNNABLE_WORDS)
    ):
        score += 0.4

    gain_low = gain.lower()
    if any(re.search(rf"\b{re.escape(phrase)}\b", gain_low) for phrase in _MECHANISM_PHRASES):
        score += 0.3

    words = set(re.findall(r"\w+", (title + " " + gain).lower()))
    specificity = min(1.0, len(words) / 25.0)
    score += 0.3 * specificity
    return max(0.0, min(1.0, score))
