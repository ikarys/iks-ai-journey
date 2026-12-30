#!/usr/bin/env python3
"""Generate one image on the local GPU through llama-swap, and write it as a PNG.

llama-swap loads the image model on the request and unloads the models that do not fit next to it. An
unloaded LLM comes back on its next request, so this also works for an agent that runs on that LLM.

Usage: generate.py --url URL --model ID [--size WxH] [--ref IMG]... [--lora FILE[:STRENGTH]]... PROMPT OUT.png

--ref passes reference images to a model that can edit, --lora a style file made for the model
(both: stable-diffusion.cpp only).
"""
import argparse
import base64
import json
import sys
import urllib.error
import urllib.request

TIMEOUT_S = 1200  # a big model can take minutes to load before it draws


def with_loras(prompt, loras):
    """The prompt followed by the tag in which stable-diffusion.cpp reads its LoRAs."""
    if not loras:
        return prompt
    if "<sd_cpp_extra_args>" in prompt:
        sys.exit("the prompt already has a <sd_cpp_extra_args> tag: add the LoRA there, without --lora")
    entries = []
    for lora in loras:
        path, _, strength = lora.rpartition(":")
        try:
            entries.append({"path": path, "multiplier": float(strength)} if path else {"path": lora, "multiplier": 1.0})
        except ValueError:
            sys.exit(f"--lora {lora}: the strength after ':' must be a number")
    return f"{prompt} <sd_cpp_extra_args>{json.dumps({'lora': entries})}</sd_cpp_extra_args>"


def request_for(url, model, prompt, size, refs):
    """(url, body) of the generation call. References only exist on the sd.cpp WebUI-like API."""
    if not refs:
        return f"{url}/v1/images/generations", {
            "model": model, "prompt": prompt, "size": size, "response_format": "b64_json"}
    width, height = map(int, size.split("x"))
    images = []
    for path in refs:
        with open(path, "rb") as f:
            images.append(base64.b64encode(f.read()).decode())
    return f"{url}/sdapi/v1/txt2img", {
        "model": model, "prompt": prompt, "width": width, "height": height, "extra_images": images}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--url", required=True, help="llama-swap base URL, without /v1")
    p.add_argument("--model", required=True, help="image model id")
    p.add_argument("--size", default="1024x1024")
    p.add_argument("--ref", action="append", default=[], help="reference image (repeatable)")
    p.add_argument("--lora", action="append", default=[], metavar="FILE[:STRENGTH]",
                   help="full path of a LoRA made for this model, strength 1.0 by default (repeatable)")
    p.add_argument("prompt")
    p.add_argument("out")
    a = p.parse_args()

    url, body = request_for(a.url.rstrip("/"), a.model, with_loras(a.prompt, a.lora), a.size, a.ref)
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
            res = json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code}: {e.read().decode(errors='replace')[:500]}")
    with open(a.out, "wb") as f:
        f.write(base64.b64decode(res["images"][0] if a.ref else res["data"][0]["b64_json"]))
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
