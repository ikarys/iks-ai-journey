#!/usr/bin/env python3
"""Self-check for refine.py: python3 test_refine.py"""
from refine import ASK, loaded


def model(name, writes, state, **more):
    return {"id": name, "architecture": {"output_modalities": [writes]}, "status": {"value": state}, **more}


talks = {"capabilities": {"tools": True}}
models = [
    model("painter", "image", "loaded", **talks),
    model("embeddings", "text", "loaded"),
    model("asleep", "text", "unloaded", **talks),
    model("awake", "text", "loaded", **talks),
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

print("ok")
