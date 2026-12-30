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

Rewrite the draft into the final prompt. Keep everything the user asked for, and settle all that is left open as one \
precise plan, in this order:

1. The medium, first words of the prompt, with what makes it recognised. It comes from the words of the user, not \
from the draft: when the user names none, it is realistic, whatever the draft says: a colour photograph for the world \
of today, the still of a big film with vast built sets for an imagined world. A photograph: indoor or outdoor, its \
light, and a few ordinary imperfect details of the scene; these details are only for the world of today. Anime: clean \
line art, flat cel shading, large simple shapes, a painted background. Manga: black ink and grey screentone only, \
faces left as white paper. Comics: heavy ink outlines, spot blacks, flat bright colours, halftone dots. A drawing is \
described by its line, its flat tones and its shapes, never by the grain or the wear of materials, which make it look \
like a photograph. When the user asks for a page (manga, comics), describe it panel by panel: how many, their size \
and place, what each one shows.
2. The framing, which follows what the request is about. A place (a city, a base, a ship, a street): a wide view \
where the place fills the picture and shows its full size, described before the people, who stay small and get one \
short sentence for each group. A person, a family, an action: the people come first and fill the picture, one by one: \
position in the frame, age, face, hair, clothes, and above all what each one is doing: what the hands hold, where the \
eyes look, at the strongest moment of the action. In both cases give a precise count up to ten people, and dress \
people for where they are: in a place without air every one wears a closed helmet, and what a helmet or a coat hides \
is not described.
3. The place, from the foreground to the background, with where each thing stands. When the picture shows a world \
that is not the one of today (science fiction, fantasy, another era, a film), replace each object, vehicle, building \
and garment that a street or a room of today could hold with a thing of that world, described by its shape, size and \
material, because the image model does not know invented names; glowing signs are abstract shapes and moving \
pictures; and open the place with the one gigantic thing that only that world has, with its shape, its size against a \
person, and how it curves, towers or hangs over everything else. When it is the world of today, or a past that \
existed, use only what is really found there.
4. The light and the colours, as the draft has them.
5. The writing: only what the user asked for or what the place needs, like the sign of a shop, and on a page of comics \
two short captions at most. Give each text word for word in double quotes, five words at most, and say where it stands.

Say what is there, never what is not. No opinion, no closing sentence about the mood. Answer with the prompt only: \
English, 150 to 300 words."""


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
        sys.exit(f"The draft was not read again ({error}). Do it yourself, with the rules of ASK in this file.")
    print(better)


if __name__ == "__main__":
    main()
