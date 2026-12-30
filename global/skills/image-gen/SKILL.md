---
name: image-gen
description: Generate an image from a text prompt on the user's local GPU when the user asks for an image, an illustration, an icon or a picture. One script asks the local llama-swap server for the image and writes a PNG.
---

# Image generation

Only when the local environment file gives a llama-swap URL and an image model; otherwise say image
generation is not set up on this machine and stop.

## Generate

Run `generate.py` from this skill's directory:

```sh
python3 <skill dir>/generate.py --url <llama-swap URL> --model <image model id> "<prompt>" <out>.png
```

- The server loads the image model by itself and unloads what does not fit next to it. An unloaded LLM
  comes back on its next request, even if it is the one running the agent: nothing to restore.
- Usually well under a minute, more for the first load of a big model: allow a 10-minute timeout.
- `--size WxH` for another size (default 1024x1024).
- To edit or stay faithful to an existing picture, pass it with `--ref <file>` (repeatable), with a model
  that can edit; a text-to-image model ignores the reference.

- For a style, `--lora <full path>:<strength>` (repeatable). A LoRA works with one model only, and needs its
  own words in the prompt: without them it changes almost nothing. The `image-prompt` skill lists the
  tested ones, with their words, their strength and how to find their folder.

## Then

- Save to the path the user gave, else `images/<short-slug>.png` in the working directory.
- Open the file to check it shows what was asked; retry with a sharper prompt at most twice.

## Prompts

Load the `image-prompt` skill first: it says how to write the prompt, and which model to take. Without it, write in
English, concrete: subject, setting, style, lighting, framing.
