---
name: flux2-klein
description: Generate and edit images with FLUX.2 [klein] 4B running locally (MCP server "klein", stable-diffusion.cpp). Use whenever the user mentions FLUX.2, flux2, klein 4B, local klein or klein v2, or asks to create, retouch or combine images on this machine, offline or when the Hominfer launcher is unavailable, even without naming the model. Explains how to write the prompt, pick size and seed, and fix a failed result. For FLUX.3 Klein on Hominfer use flux3-klein, whose prompt rules differ.
---

# FLUX.2 [klein] 4B, local

A fast distilled model. **It receives the prompt as is**: nothing enriches it first. Quality depends on what you write, not on the settings.

If the user does not give a version: take `flux3-klein` when a Klein model is `ready` on Hominfer, otherwise this skill. Say which one you use.

## Calling the model

Tools of the `klein` MCP server (the prefix varies by application):

- `generate_image`: `prompt`, `width`, `height`, `seed`
- `edit_image`: `prompt`, `images` (absolute paths), `width`, `height`, `seed`

The server already sets the right values for the distilled model: 4 steps, CFG 1, euler. Raising steps or CFG does not fix a failed image: rework the prompt.

| Parameter | Rule |
|---|---|
| Size | 256 to 1024 per side, rounded to a multiple of 16. Default 768×768. |
| Size when editing | Without `width` **and** `height`, keeps the first image's proportions, long side 768. |
| Reference images | 3 at most; the server silently ignores the rest. |
| Seed | Always pass one. New image: a random number, not 42 out of habit, or a repeated request returns the same image. Comparing two prompts: the same seed. |
| Duration | Tens of seconds, stopped at 300 s. One generation at a time. |

The tool returns the path of the saved image. Originals are never modified.

If the MCP tools are not available, call the same server from the shell, with the server path given by the local environment file:

```bash
python3 <klein MCP server> <<'EOF'
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"generate_image","arguments":{"prompt":"...","width":768,"height":768,"seed":1}}}
EOF
```

The JSON request must fit on one line. Allow a command timeout of at least 330 s.

## Writing a creation prompt

Translate the request into **English**, in full sentences, not a keyword list. Aim for 40 to 100 words: beyond that, details compete. Put the essential first:

1. **Subject**: concrete (age, material, color, action)
2. **Setting**
3. **Light**: source, direction, quality, temperature. Often what changes the result most.
4. **Framing**: distance, angle, space left free
5. **Style**, optionally at the end as `Style: ... Mood: ...`

**Request:** "a red teapot on a table"

**Prompt:** `A round red ceramic teapot with a glossy glaze sits on a worn oak table, slightly left of centre. Soft morning light enters from a window on the right and leaves a long, gentle shadow across the wood. Close three-quarter view at table height, with a plain cream wall out of focus behind. Style: natural still-life photography. Mood: quiet, warm.`

- **Describe what is present.** No negative prompt: it has no effect at CFG 1, and naming a thing to avoid can make it appear. "no people" becomes `an empty street`.
- **No filler** (`masterpiece`, `8k`, `best quality`) and no weight syntax `(word:1.3)`.
- **One style.** Contradictory styles give a muddy result.
- **Text in the image**: short, in double quotes, with position, font and color. Proofread the result letter by letter, the model makes mistakes.
- Do not add an important element the user did not ask for. Only complete light, framing and materials.

## Writing an edit prompt

The reference image already shows the scene: do not describe it again. Give:

1. the target, unambiguous (`the mug on the left`);
2. the wanted final state, concrete (`matte navy blue`);
3. the 2 or 3 elements that could shift and must stay.

`Change the mug on the left to matte navy blue. Keep its shape, the lighting and the rest of the image unchanged.`

- **One change per pass** when the request holds several delicate ones. Restart from the original rather than chaining edits: drift accumulates.
- Recoloring and material changes are reliable. Pose and geometry changes are less so.
- A long inventory of things to keep drowns the requested change.

**Several images**: name them by position, in the order of `images`, and give each a role. The base image goes first.

`Place the ceramic lamp from image 2 on the left end of the sideboard in image 1. Match the warm light of image 1 and keep the rest of the room unchanged.`

## Check, then fix

Open the image and compare it with the request before calling it a success: subject, number of elements, hands and faces, text, parts meant to stay identical.

| Problem | Fix |
|---|---|
| Detail ignored | Move it earlier and shorten the rest |
| Bland result | Specify light, material and framing |
| The edit changes nothing | Shorten, start with the verb, describe the final state |
| The edit changes too much | A single target, plus one short preservation clause |
| Colors drift | Add `keep the original colours and white balance`, restart from the original |
| Wrong text | Fewer words, another seed, or add the text afterwards with another tool |
| Broken anatomy | Another seed, simpler pose, subject larger in the frame |
| Out of memory, timeout | Reduce the size (768, then 512) |

Change one thing at a time, with the same seed. After 3 attempts without progress, show the best one, say what blocks and offer `flux3-klein`.

In your answer, give the file path, the seed and the prompt used, so the image can be made again.

## Good to know

- Apache 2.0 license for the 4B version (the 9B is non-commercial).
- The model is not a source of facts: diagrams, maps and figures will be invented.
- LoRA: training is done on the *Base* version. The local MCP server does not load LoRAs.
- Do not mix components: FLUX.2 VAE (not the FLUX.1 one) and Qwen3-4B encoder.
- Status: these rules come from the documentation below; this skill has not been checked against generated images.

Sources: [model card](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B), [BFL prompting reference](https://docs.bfl.ml/guides/prompting_unified_reference.md), [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp/blob/master/docs/models/flux2.md), [fal.ai guide](https://fal.ai/learn/devs/flux-2-klein-prompt-guide). The 40 to 100 word range and the fix table come from third-party guides and usage, not from BFL.
