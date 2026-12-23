---
name: image-gen
description: Generate an image from a text prompt on the user's local GPU when the user asks for an image, an illustration, an icon or a picture. One script swaps the GPU to the image model, generates a PNG and swaps the previous model back.
---

# Image generation

Only when the local environment file gives a Hominfer launcher URL; otherwise say image generation is
not set up on this machine and stop.

## Generate

Run `generate.py` from this skill's directory, as one command:

```sh
python3 <skill dir>/generate.py --launcher <launcher URL> "<prompt>" <out>.png
```

- It finds the launcher's image model (`--model <id>` if there are several), notes which model holds
  the GPU, swaps the image model in, generates, writes the PNG and always swaps the previous model back.
- It works whether the agent runs on a cloud model or on the local LLM being swapped out: everything
  happens inside the one tool call, so never split it into separate swap and generate commands.
- Takes 1 to 3 minutes (two swaps and the first load of the weights): allow a 10-minute timeout.
- `--size WxH` for another size (default 1024x1024).
- To edit or stay faithful to an existing picture, pass it with `--ref <file>` (repeatable) and
  `--model <image-editing model id>`; a text-to-image model ignores the reference.

## Then

- Save to the path the user gave, else `images/<short-slug>.png` in the working directory.
- Open the file to check it shows what was asked; retry with a sharper prompt at most twice.
- Several images: tell the user each one costs two swaps.

## Prompts

Write the prompt in English, concrete: subject, setting, style, lighting, framing.
