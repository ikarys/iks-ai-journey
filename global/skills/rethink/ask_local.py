#!/usr/bin/env python3
"""Send one prompt to the local OpenAI-compatible LLM and save its answer.

Usage: ask_local.py [--effort xhigh|high|medium|low] PROMPT_FILE OUT_FILE
       (PROMPT_FILE "-" reads stdin; default effort xhigh)
Endpoint: $LOCAL_LLM_URL, else 127.0.0.1:8000, else the Windows host seen from WSL.
Exit 2 if no endpoint answers, 3 if the model returns no content.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request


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


def get_json(url, body=None, timeout=5):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--effort", default="xhigh", choices=["xhigh", "high", "medium", "low"])
    p.add_argument("prompt_file")
    p.add_argument("out_file")
    a = p.parse_args()
    prompt = sys.stdin.read() if a.prompt_file == "-" else open(a.prompt_file, encoding="utf-8").read()
    for base in candidates():
        try:
            model = get_json(f"{base}/v1/models")["data"][0]["id"]
            break
        except Exception:
            continue
    else:
        print("local LLM unreachable (set LOCAL_LLM_URL)", file=sys.stderr)
        sys.exit(2)
    reply = get_json(f"{base}/v1/chat/completions", {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 32000,
        "reasoning_effort": a.effort,
    }, timeout=1800)
    content = (reply["choices"][0]["message"].get("content") or "").strip()
    if not content:
        print("model returned no content (reasoning ate the budget?)", file=sys.stderr)
        sys.exit(3)
    with open(a.out_file, "w", encoding="utf-8") as f:
        f.write(content + "\n")
    print(f"{model} @ {base} ({a.effort}): {len(content)} chars -> {a.out_file}")


if __name__ == "__main__":
    main()
