#!/usr/bin/env python3
"""Self-check for refine.py: python3 test_refine.py"""
import json

from refine import ASK, IMAGE_MODEL, PICK, RECIPE, STYLES, loaded, lora_folder, picked, with_lora


def model(name, writes, state, **more):
    return {"id": name, "architecture": {"output_modalities": [writes]}, "status": {"value": state}, **more}


talks = {"capabilities": {"tools": True}}
models = [
    model("painter", "image", "loaded", **talks),
    model("embeddings", "text", "loaded"),
    model("asleep", "text", "unloaded", **talks),
    model("helper", "text", "loaded", context_length=8192, **talks),
    model("awake", "text", "loaded", context_length=131072, **talks),
]
assert loaded(models) == "awake"
try:
    loaded(models[:3])
except ValueError as error:
    assert "--model" in str(error)
else:
    raise AssertionError("a model that is not loaded was picked")

filled = ASK.format(request="a {fox}", draft="a red fox")
assert "a {fox}" in filled and "a red fox" in filled

assert "a {fox}" in PICK.format(request="a {fox}", styles="1. x")
assert picked("1") is STYLES[0] and picked(" 2. ") is STYLES[1]
assert [picked(answer) for answer in ("0", "", "none", "-1", "99", "1 or 2")] == [None] * 6

command = "sd-server --steps 16\n --lora-model-dir /l --x"
running = [{"model": "other", "cmd": "x"}, {"model": IMAGE_MODEL, "cmd": command}]
assert lora_folder(running) == "/l"

name = STYLES[0]["file"]
def split(text):
    before, _, after = with_lora(text, STYLES[0], [name], "/l").partition("<sd_cpp_extra_args>")
    extra, _, after = after.partition("</sd_cpp_extra_args>")
    return before, json.loads(extra), after


style = f"In the {STYLES[0]['trigger']} style."
use = {"lora": [{"path": f"/l/{name}", "multiplier": STYLES[0]["strength"]}]}
assert split("A fox. It runs.") == ("A fox. ", use, f" {style} It runs.")
assert split("A fox.") == ("A fox. ", use, f" {style}")
bare = {key: value for key, value in STYLES[0].items() if key != "trigger"}
assert with_lora("A fox. It runs.", bare, [name], "/l").endswith("</sd_cpp_extra_args> It runs.")
proposal = with_lora("a fox", STYLES[0], [], "/l")
assert proposal.startswith("a fox\n\nFOR THE USER") and STYLES[0]["link"] in proposal and "<sd_cpp" not in proposal

for one in STYLES:
    assert one["style"] and ("recipe" in one) != ("file" in one)
    assert "recipe" not in one or one["recipe"] in RECIPE.format(**one)

print("ok")
