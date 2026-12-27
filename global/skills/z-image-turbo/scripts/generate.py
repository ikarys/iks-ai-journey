#!/usr/bin/env python3
"""Generate an image with a local Z-Image-Turbo (stable-diffusion.cpp), with optional LoRAs.

The prompt comes from --prompt, --prompt-file or standard input (the safest: no quoting issue).
Examples:

    generate.py --width 1024 --height 1024 <<'EOF'
    Full-color outdoor photograph of ...
    EOF

    generate.py --info                       # model files and available LoRAs
    generate.py --lora watercolor:0.8 ...    # a LoRA from the LoRA folder, weight 0.8

Paths come from SD_CLI, ZIMAGE_DIR, ZIMAGE_MODEL, ZIMAGE_LLM, ZIMAGE_LORA_DIR and ZIMAGE_OUT.
"""
import argparse
import fcntl
import json
import os
import random
import re
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path


def env_path(name, default):
    return Path(os.environ.get(name) or default).expanduser()


BASE = env_path("ZIMAGE_DIR", "~/models/z-image-turbo")
CLI = env_path("SD_CLI", shutil.which("sd-cli") or "sd-cli")
LORAS = env_path("ZIMAGE_LORA_DIR", BASE / "loras")
OUT = env_path("ZIMAGE_OUT", "~/Pictures/z-image")
MODEL = env_path("ZIMAGE_MODEL", BASE / "z_image_turbo_q4_k_m.gguf")
VAE = BASE / "ae.safetensors"
LLM = env_path("ZIMAGE_LLM", BASE / "qwen_3_4b.safetensors")
FILES = (("engine", CLI), ("model", MODEL), ("vae", VAE), ("text encoder", LLM))

MIN_SIDE, MAX_SIDE = 256, 1536
MAX_PIXELS = 1_100_000  # beyond this, an image takes minutes on an integrated GPU
DEFAULT_WEIGHT = 0.8


def fail(msg):
    print(f"Error: {msg}", file=sys.stderr)
    sys.exit(1)


def snap(n):
    return max(MIN_SIDE, min(MAX_SIDE, round(n / 16) * 16))


def fit(w, h):
    """Round to a multiple of 16 and shrink when the image exceeds MAX_PIXELS."""
    w, h = snap(w), snap(h)
    if w * h > MAX_PIXELS:
        k = (MAX_PIXELS / (w * h)) ** 0.5
        w, h = (max(MIN_SIDE, int(v * k) // 16 * 16) for v in (w, h))
    return w, h


def lora_files():
    if not LORAS.is_dir():
        return {}
    return {p.relative_to(LORAS).with_suffix("").as_posix(): p
            for p in sorted(LORAS.rglob("*")) if p.suffix.lower() == ".safetensors"}


def lora_note(path):
    """The user's note (NAME.txt), then hints read from the LoRA file."""
    bits = []
    txt = path.with_suffix(".txt")
    if txt.is_file():
        bits.append(" ".join(txt.read_text(errors="replace").split())[:300])
    try:
        with open(path, "rb") as f:
            n = struct.unpack("<Q", f.read(8))[0]
            meta = json.loads(f.read(n)).get("__metadata__") or {} if n < 50_000_000 else {}
    except (OSError, ValueError, struct.error):
        meta = {}
    for key, label in (("modelspec.trigger_phrase", "trigger"), ("ss_base_model_version", "base"),
                       ("modelspec.architecture", "architecture")):
        if meta.get(key):
            bits.append(f"{label}: {str(meta[key])[:80]}")
    return " | ".join(bits)


def info():
    for label, p in FILES:
        size = f"{p.stat().st_size / 1e9:.2f} GB" if p.is_file() else "MISSING"
        print(f"{label:14} {p}  ({size})")
    files = lora_files()
    print(f"\nLoRA folder: {LORAS}")
    if not files:
        print("No LoRA. Drop .safetensors files made for Z-Image or Z-Image-Turbo there.")
    for name, p in files.items():
        note = lora_note(p)
        print(f"  {name}  ({p.stat().st_size / 1e6:.0f} MB)" + (f"  -- {note}" if note else ""))
    print(f"\nImages are saved in: {OUT}")


def resolve_lora(spec, files):
    name, _, weight = spec.partition(":")
    name = re.sub(r"\.safetensors$", "", name.strip(), flags=re.I)
    try:
        weight = float(weight) if weight else DEFAULT_WEIGHT
    except ValueError:
        fail(f"invalid LoRA weight in '{spec}' (expected: name or name:0.8)")
    match = [k for k in files if k.lower() == name.lower()] or \
            [k for k in files if k.lower().split("/")[-1] == name.lower()]
    if len(match) != 1:
        fail(f"LoRA '{name}' not found in {LORAS}. Available: {', '.join(files) or 'none'}")
    return match[0], weight


def read_prompt(a):
    if a.prompt:
        prompt = a.prompt
    elif a.prompt_file:
        prompt = Path(a.prompt_file).expanduser().read_text()
    elif not sys.stdin.isatty():
        prompt = sys.stdin.read()
    else:
        fail("no prompt: use --prompt, --prompt-file or standard input")
    prompt = " ".join(prompt.split())
    if not prompt:
        fail("the prompt is empty")
    return prompt


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prompt", help="prompt text; otherwise --prompt-file or standard input")
    ap.add_argument("--prompt-file")
    ap.add_argument("--width", type=int, default=1024)
    ap.add_argument("--height", type=int, default=1024)
    ap.add_argument("--seed", type=int, help="random when absent; printed in the result")
    ap.add_argument("--steps", type=int, default=8, help="default 8 (Turbo model)")
    ap.add_argument("--lora", action="append", default=[], metavar="NAME[:WEIGHT]",
                    help=f"LoRA from the LoRA folder, repeatable; default weight {DEFAULT_WEIGHT}")
    ap.add_argument("--out", help="PNG path; otherwise a dated name in the image folder")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--info", action="store_true", help="show files and LoRAs, without generating")
    a = ap.parse_args()

    if a.info:
        return info()

    prompt = read_prompt(a)
    for label, p in FILES:
        if not p.is_file():
            fail(f"{label} not found: {p}")

    files = lora_files()
    used = [resolve_lora(s, files) for s in a.lora]
    for name, weight in used:
        prompt += f" <lora:{name}:{weight:g}>"
    need_lora_dir = bool(used) or "<lora:" in prompt

    w, h = fit(a.width, a.height)
    if (w, h) != (a.width, a.height):
        print(f"Size adjusted: {a.width}x{a.height} -> {w}x{h}", file=sys.stderr)
    seed = a.seed if a.seed is not None and a.seed >= 0 else random.randint(1, 2**31 - 1)
    steps = max(1, min(30, a.steps))

    OUT.mkdir(parents=True, exist_ok=True)
    if a.out:
        out = Path(a.out).expanduser().resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
    else:
        out = OUT / f"z-image-{time.strftime('%Y%m%d-%H%M%S')}-{time.time_ns() % 1000000:06d}.png"

    cmd = [str(CLI), "--diffusion-model", str(MODEL), "--vae", str(VAE), "--llm", str(LLM),
           "--cfg-scale", "1.0", "--sampling-method", "euler", "--steps", str(steps),
           "--offload-to-cpu", "-W", str(w), "-H", str(h), "--seed", str(seed),
           "-p", prompt, "-o", str(out)]
    if need_lora_dir:
        cmd += ["--lora-model-dir", str(LORAS)]

    with open(OUT / ".lock", "w") as lock:  # one Z-Image generation at a time
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print("Another Z-Image generation is running, waiting...", file=sys.stderr)
            fcntl.flock(lock, fcntl.LOCK_EX)
        start = time.time()
        try:
            p = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True, errors="replace", timeout=a.timeout)
        except subprocess.TimeoutExpired:
            fail(f"stopped after {a.timeout} s; try a smaller size")
        duration = time.time() - start

    log = p.stdout or ""
    if p.returncode or not out.is_file():
        fail(f"sd-cli failed (code {p.returncode}):\n{log[-1500:]}")
    lora_txt = ""
    if need_lora_dir:
        lines = [line.strip()[:200] for line in log.splitlines() if "lora" in line.lower()
                 and re.search(r"appl|tensor|unused|fail|not found|skip|error", line, re.I)]
        lora_txt = "\nLoRA: " + (", ".join(f"{n}:{wt:g}" for n, wt in used) or "tags from the prompt")
        if lines:
            lora_txt += "\n" + "\n".join("  " + line for line in lines[-6:])
    print(f"Image saved: {out} ({w}x{h}, seed {seed}, {steps} steps, {duration:.0f} s){lora_txt}")


if __name__ == "__main__":
    main()
