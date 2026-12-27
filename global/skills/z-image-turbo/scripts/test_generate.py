#!/usr/bin/env python3
"""Self-check for generate.py, with a fake engine and fake model files: python3 test_generate.py"""
import json
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).with_name("generate.py")
FAKE_ENGINE = """#!/usr/bin/env python3
import json, sys
args = sys.argv[1:]
open(args[args.index("-o") + 1], "w").write(json.dumps(args))
print("(60 / 60) LoRA tensors have been applied")
"""

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "loras").mkdir()
    for name in ("z_image_turbo_q4_k_m.gguf", "ae.safetensors", "qwen_3_4b.safetensors"):
        (root / name).touch()
    engine = root / "sd-cli"
    engine.write_text(FAKE_ENGINE)
    engine.chmod(0o755)
    header = json.dumps({"__metadata__": {"modelspec.trigger_phrase": "wtrc style"}}).encode()
    (root / "loras/watercolor.safetensors").write_bytes(struct.pack("<Q", len(header)) + header)
    (root / "loras/watercolor.txt").write_text("soft washes")
    (root / "loras/broken.safetensors").write_bytes(b"x")
    env = {k: v for k, v in os.environ.items() if not k.startswith("ZIMAGE_")}
    env |= {"ZIMAGE_DIR": tmp, "SD_CLI": str(engine), "ZIMAGE_OUT": str(root / "out")}

    def run(*args, stdin="", **extra):
        return subprocess.run([sys.executable, str(SCRIPT), *args], input=stdin, text=True,
                              capture_output=True, env=env | extra)

    def engine_args(*args, stdin="a cat"):
        out = root / "image.png"
        r = run(*args, "--out", str(out), stdin=stdin)
        assert r.returncode == 0, r.stderr
        return json.loads(out.read_text()), r.stdout

    listing = run("--info").stdout
    assert "watercolor" in listing and "soft washes | trigger: wtrc style" in listing, listing
    assert "broken" in listing and "MISSING" not in listing, listing
    assert "MISSING" in run("--info", ZIMAGE_MODEL=str(root / "absent.gguf")).stdout

    args, out = engine_args("--seed", "7", stdin="a  cat\non a mat\n")
    assert args[args.index("-p") + 1] == "a cat on a mat", args
    assert args[args.index("--seed") + 1] == "7" and "--lora-model-dir" not in args, args
    assert "1024x1024, seed 7, 8 steps" in out, out

    for asked, given in (((1536, 1536), (1040, 1040)), ((1024, 1536), (848, 1280)), ((100, 519), (256, 512))):
        args, _ = engine_args("--width", str(asked[0]), "--height", str(asked[1]))
        assert (args[args.index("-W") + 1], args[args.index("-H") + 1]) == tuple(map(str, given)), (asked, args)

    args, out = engine_args("--lora", "Watercolor.safetensors:0.6")
    assert args[args.index("-p") + 1] == "a cat <lora:watercolor:0.6>", args
    assert "--lora-model-dir" in args and "(60 / 60)" in out, (args, out)
    assert "<lora:watercolor:0.8>" in engine_args("--lora", "watercolor")[0][args.index("-p") + 1]

    for bad, message in ((("--lora", "missing"), "not found"), (("--lora", "watercolor:x"), "invalid LoRA weight")):
        r = run(*bad, stdin="a cat")
        assert r.returncode == 1 and message in r.stderr, r.stderr
    assert "the prompt is empty" in run(stdin=" \n").stderr

print("ok")
