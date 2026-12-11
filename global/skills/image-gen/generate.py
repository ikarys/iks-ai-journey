#!/usr/bin/env python3
"""Generate one image on the local GPU through a Hominfer launcher, in a single call.

Finds the launcher's image model, remembers which models hold the GPU, swaps the image model in,
generates, writes the PNG, then swaps the previous models back (even on failure). Because it all
happens inside one tool call, it also works for an agent that runs on the local LLM it swaps out:
that model is not answering while the tool runs, and is back before the agent's next model call.

Usage: generate.py --launcher URL [--model ID] [--size WxH] PROMPT OUT.png
"""
import argparse
import base64
import json
import sys
import urllib.request

SWAP_TIMEOUT_S = 700  # the launcher waits up to 10 minutes for a model to be ready
FIRST_IMAGE_TIMEOUT_S = 600  # weights load on the first request


def call(url, body=None, timeout=30):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def swap(launcher, model_id):
    return call(f"{launcher}/api/swap/{model_id}", {}, SWAP_TIMEOUT_S)


def pick_image_model(models, wanted):
    images = [k for k, m in models.items() if m.get("kind") == "image"]
    if wanted:
        if wanted not in models:
            sys.exit(f"no model '{wanted}' in the launcher")
        return wanted
    if len(images) != 1:
        sys.exit(f"expected one image model in the launcher, found {images or 'none'}: pass --model")
    return images[0]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--launcher", required=True, help="Hominfer base URL")
    p.add_argument("--model", help="image model id (default: the launcher's only image model)")
    p.add_argument("--size", default="1024x1024")
    p.add_argument("prompt")
    p.add_argument("out")
    a = p.parse_args()
    launcher = a.launcher.rstrip("/")

    models = call(f"{launcher}/api/models")["models"]
    image_id = pick_image_model(models, a.model)
    status = call(f"{launcher}/api/status")["models"]
    previous = [k for k, s in status.items() if s["state"] == "ready" and s["on_gpu"] and k != image_id]

    m = models[image_id]
    api = f"http://127.0.0.1:{m['port']}{m.get('endpoint') or '/v1'}"
    try:
        swap(launcher, image_id)
        res = call(f"{api}/images/generations",
                   {"prompt": a.prompt, "size": a.size, "response_format": "b64_json"}, FIRST_IMAGE_TIMEOUT_S)
        with open(a.out, "wb") as f:
            f.write(base64.b64decode(res["data"][0]["b64_json"]))
        print(f"wrote {a.out}")
    finally:
        if previous:  # ponytail: one model back; a swap stops the others on the GPU anyway
            print(f"swapped back: {swap(launcher, previous[0])}")


if __name__ == "__main__":
    main()
