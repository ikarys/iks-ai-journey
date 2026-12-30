#!/usr/bin/env python3
"""Reads the draft of an image prompt with a fresh eye, and prints a better one.

A model does not correct a draft it has just written: the same model, asked apart and shown only the draft, does.
When the user asks for a style of styles.json, it is used: a recipe (words that open the prompt), or a LoRA, which is
When the user asks for a style of styles.json, it is used: a recipe (words that open the prompt) or a LoRA, which is
it in styles.json, with "tested" at true once the same prompt with the same seed is clearly better with it.
Usage: refine.py --url URL [--model ID] [--no-lora] "<request of the user>" "<draft>"
"""

import argparse
import json
import shlex
import sys
import urllib.request
from pathlib import Path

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
2. The framing, which follows what the request is about. A place (a city, a base, a ship, a street): a wide view where \
the place fills the picture and shows its full size, described before the people, who stay small. They are never a \
uniform crowd: name three to five people or small groups that differ in age, looks, body and clothes, with where each \
one is and what it is busy with, in one short sentence each. A person, a family, an action: the people come first and \
fill the picture, one by one: position in the frame, age, face, hair, clothes, and above all what each one is doing: \
what the hands hold, where the eyes look, at the strongest moment of the action. In both cases give a precise count up \
to ten people, and dress people for where they are: in a place without air every one wears a closed helmet, and what a \
helmet or a coat hides is not described.
3. The place, from the foreground to the background, with where each thing stands: precise objects (eight to twelve \
when the place is the subject, four to six when people are), each with its material or its colour, and none of them \
vague ("various machines", "futuristic buildings"). A building has a type, a number of floors, a roof, windows and a \
material; behind the first ones, say what stands on the left, on the right and at the far end. When the picture shows \
a world that is not the one of today (science fiction, fantasy, another era, a film), replace each object, vehicle, \
building and garment that a street or a room of today could hold with a thing of that world, described by its shape, \
size and material, because the image model does not know invented names; this holds for the things of an older time \
too: in the future, even farming, cooking or trade is done in the buildings, with the tools and in the clothes of the \
future, never those of an old village; glowing signs are abstract shapes and moving pictures; and open the place with \
the one gigantic thing that only that world has, with its shape, its size against a person, and how it curves, towers \
or hangs over everything else. When it is the world of today, or a past that existed, use only what is really found \
there.
4. The light and the colours, as the draft has them.
5. The writing: only what the user asked for or what the place needs, like the sign of a shop, and on a page of comics \
two short captions at most. Give each text word for word in double quotes, five words at most, and say where it stands.

Say what is there, never what is not. No opinion, no closing sentence about the mood. Answer with the prompt only: \
English, 200 to 350 words."""

PICK = """A user asked for this picture:
{request}

Styles:
{styles}

Which of these styles fits the request? A drawn or painted style fits only when the user asks for it, by its name or \
by an unmistakable description: a drawing of another style gets 0. Answer with the number only, 0 for none."""

RECIPE = """

The user wants the style below, and it wins over the rules that follow. It is already written at the start of the \
prompt: do not write a medium, start at the framing. Give things no other colour than those of the style, and say for \
each one which part the light catches and which part is lost. Name six things at most, people included. 80 to 150 words.
Style: {recipe}"""

IMAGE_MODEL = "flux3_klein"  # the LoRAs of styles.json are made for this one only
STYLES = json.loads(Path(__file__).with_name("styles.json").read_text(encoding="utf-8"))


def call(url, body=None):
    """Asks the server, and reads its answer."""
    data = json.dumps(body).encode() if body else None
    request = urllib.request.Request(url, data, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as answer:
        return json.load(answer)


def loaded(models):
    """The model that talks and is loaded: asking for another one would unload the one that runs the agent."""
    talking = [
        model
        for model in models
        if "text" in model.get("architecture", {}).get("output_modalities", [])
        and model.get("capabilities")
        and model.get("status", {}).get("value") == "loaded"
    ]
    if not talking:
        raise ValueError("no model that talks is loaded: name one with --model")
    # Small helpers can be loaded next to it: the one that runs the agent has the longest context.
    return max(talking, key=lambda model: model.get("context_length", 0))["id"]


def chat(url, model, ask):
    """One question, one answer."""
    said = call(f"{url}/chat/completions", {"model": model, "messages": [{"role": "user", "content": ask}]})
    return (said["choices"][0]["message"].get("content") or "").strip()


def picked(answer):
    """The style whose number the model gave, or None."""
    number = answer.strip(" .")
    return STYLES[int(number) - 1] if number.isdecimal() and 1 <= int(number) <= len(STYLES) else None


def lora_folder(running):
    """The folder where the image server reads its LoRAs, as its command line says."""
    for model in running:
        if model["model"] == IMAGE_MODEL:
            words = shlex.split(model["cmd"])
            return words[words.index("--lora-model-dir") + 1]
    raise ValueError(f"{IMAGE_MODEL} is not running")


def with_lora(prompt, lora, installed, folder):
    """The prompt that uses the LoRA, or the prompt alone and a proposal for the user."""
    if lora["file"] in installed:
        # The OpenAI route of the server takes full paths only. Block and trigger stand inside the prompt:
        # at its start or its end, agents left them out.
        use = {"lora": [{"path": f"{folder}/{lora['file']}", "multiplier": lora["strength"]}]}
        block = f"<sd_cpp_extra_args>{json.dumps(use)}</sd_cpp_extra_args>"
        first, _, rest = prompt.partition(". ")
        trigger = f"In the {lora['trigger']} style. " if "trigger" in lora else ""
        return f"{first.rstrip('.')}. {block} {trigger}{rest}".strip()
    tested = "" if lora["tested"] else ", not tested yet"
    return (
        f"{prompt}\n\nFOR THE USER, not for the image model: a LoRA could bring this style closer{tested}: "
        f"{lora['style']}. {lora['link']} ({lora['size']}, licence: {lora['licence']}), "
        f"to save as {folder}/{lora['file']}"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("request")
    parser.add_argument("draft")
    parser.add_argument("--url", required=True, help="address of the OpenAI-compatible API, with /v1")
    parser.add_argument("--model", help="the one that is loaded when not given")
    parser.add_argument("--no-lora", action="store_true", help=f"when the image model is not {IMAGE_MODEL}")
    args = parser.parse_args()
    args.url = args.url.rstrip("/")
    try:
        model = args.model or loaded(call(f"{args.url}/models")["data"])
        styles = "\n".join(f"{number}. {style['style']}" for number, style in enumerate(STYLES, 1))
        style = picked(chat(args.url, model, PICK.format(request=args.request, styles=styles))) or {}
        recipe = RECIPE.format(**style) if "recipe" in style else ""
        better = chat(args.url, model, ASK.format(request=args.request + recipe, draft=args.draft))
        if not better:
            raise ValueError("the model gave an empty answer")
        better = f"{style.get('recipe', '')} {better}".strip()
    except (OSError, ValueError, KeyError, IndexError) as error:
        sys.exit(f"The draft was not read again ({error}). Do it yourself, with the rules of ASK in this file.")
    if "file" in style and not args.no_lora:
        try:
            server = args.url.removesuffix("/v1")
            # This question also starts the image model, so that it is among the running ones.
            installed = [one["path"] for one in call(f"{server}/upstream/{IMAGE_MODEL}/sdapi/v1/loras")]
            better = with_lora(better, style, installed, lora_folder(call(f"{server}/running")["running"]))
        except (OSError, ValueError, KeyError, IndexError) as error:
            print(f"The LoRA of this style was not added ({error}): the prompt is good without.", file=sys.stderr)
    print(better)


if __name__ == "__main__":
    main()
