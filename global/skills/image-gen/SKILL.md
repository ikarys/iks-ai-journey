---
name: image-gen
description: Generate an image from a text prompt on the user's local GPU when the user asks for an image, an illustration, an icon or a picture. Swaps the GPU from the local LLM to the image model, generates through an OpenAI-compatible images API, saves a PNG, then swaps back.
---

# Image generation

The GPU holds one big model at a time. Generating an image means: swap the image model in, generate,
swap the previous model back. Only use this skill when the local environment file describes an image
model; otherwise say image generation is not set up on this machine and stop.

## Facts to read from the local environment file

- the launcher's swap command (blocks until the target model is ready, stops what uses the GPU);
- the image model id and its API base URL;
- the model id to swap back to afterwards.

## Steps

1. Swap the image model in with the swap command. It returns once the server answers.
2. Request the image, `response_format` `b64_json`. Weights load on the first request: allow up to
   5 minutes for it, seconds for the next ones.

   ```sh
   curl -s --max-time 300 "$IMAGE_API/images/generations" -H 'Content-Type: application/json' \
     -d '{"prompt": "<prompt>", "size": "1024x1024", "response_format": "b64_json"}' > /tmp/image-gen.json
   python3 -c 'import base64, json, sys; d = json.load(open(sys.argv[1]));
   open(sys.argv[2], "wb").write(base64.b64decode(d["data"][0]["b64_json"]))' /tmp/image-gen.json <out>.png
   ```

3. Save to the path the user gave, else `images/<short-slug>.png` in the working directory. Open the
   file to check it shows what was asked; retry with a sharper prompt at most twice.
4. Always swap the previous model back, even when generation failed.

## Prompts

- Write the prompt in English, concrete: subject, setting, style, lighting, framing.
- Several images in a row: generate them all before swapping back, the swap is the slow part.
- Never swap from inside a turn of the model being swapped out (an agent running on the local LLM):
  the swap must be driven by code between two model calls.
