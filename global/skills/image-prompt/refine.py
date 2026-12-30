#!/usr/bin/env python3
"""Reads the draft of an image prompt with a fresh eye, and prints a better one.

A model does not correct a draft it has just written: the same model, asked apart and shown only the draft, does.
Usage: refine.py --url URL [--model ID] "<request of the user>" "<draft>"
"""

import argparse
import json
import sys
import urllib.request

ASK = """An image model draws the things it is given, and nothing else. A user asked for this picture:
{request}

Draft of the prompt:
{draft}

Rewrite the draft. First decide which case this is.

- The picture shows a world that is not the one of today (science fiction, fantasy, another era, a film). Find in the \
draft every object, vehicle, building and garment that a street or a room of today could hold, and replace each one \
with a thing that has its place only in the world asked for: vehicles, machines, architecture, clothes, devices. \
Describe its shape, size and material, because the image model does not know invented names. Keep the light, the \
colours and the mood of the draft as they are: they make the theme recognised. Glowing signs stay, as abstract shapes \
and giant moving pictures rather than writing. Behind the scene, show the scale of that world: what towers over it or \
opens beyond it.
- The picture shows the world of today. Keep its objects, add nothing strange, and make each one precise: material, \
wear, age.

In both cases keep the place, the hour, the weather and the people the user asked for, say how wide the place is \
against a person, and say what is there, never what is not. Answer with the new prompt only: English, one paragraph, \
200 words at most."""


def call(url, body=None):
    """Asks the server, and reads its answer."""
    data = json.dumps(body).encode() if body else None
    request = urllib.request.Request(url, data, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as answer:
        return json.load(answer)


def loaded(models):
    """The model that talks and is loaded: asking for another one would unload the one that runs the agent."""
    for model in models:
        writes = "text" in model.get("architecture", {}).get("output_modalities", [])
        if writes and model.get("capabilities") and model.get("status", {}).get("value") == "loaded":
            return model["id"]
    raise ValueError("no model that talks is loaded: name one with --model")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("request")
    parser.add_argument("draft")
    parser.add_argument("--url", required=True, help="address of the OpenAI-compatible API, with /v1")
    parser.add_argument("--model", help="the one that is loaded when not given")
    args = parser.parse_args()
    args.url = args.url.rstrip("/")
    try:
        model = args.model or loaded(call(f"{args.url}/models")["data"])
        ask = ASK.format(request=args.request, draft=args.draft)
        said = call(f"{args.url}/chat/completions", {"model": model, "messages": [{"role": "user", "content": ask}]})
        better = (said["choices"][0]["message"].get("content") or "").strip()
        if not better:
            raise ValueError("the model gave an empty answer")
    except (OSError, ValueError, KeyError, IndexError) as error:
        sys.exit(f"The draft was not read again ({error}). Do it yourself: replace what a place of today could hold.")
    print(better)


if __name__ == "__main__":
    main()
