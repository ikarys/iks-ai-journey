---
name: z-image-turbo
description: Load BEFORE writing the prompt whenever the user names Z-Image, z-image-turbo, zimage, "z turbo" or "Z", wants an image made with a LoRA (learned style, character, object), wants to list or try their LoRAs, or wants to generate locally while Hominfer is stopped, even if they only ask for the prompt. Holds the rules of a local Z-Image-Turbo, which cannot be guessed - generation script to run, long concrete English prompt, sizes and durations, LoRA use and weights. Image creation only. To retouch an existing image, or for an image without a given model or LoRA, use flux3-klein.
---

# Z-Image-Turbo, local

An image creation model (6 billion parameters, Tongyi-MAI), very good at realistic photos and at text in the image. On an integrated GPU it is **slow**: allow 2 minutes or more for a 1024 × 1024 image.

Two limits to know before starting:

- **Creation only.** It does not change an existing image. For a retouch, use `flux3-klein`.
- **It receives the prompt as is.** Its authors recommend having an AI enrich the request first: that is your role.

Observed: the raw request "a poster for a Christmas market with the text MARCHÉ DE NOËL" (sent in French) gave the right title, but a generic visual and three lines of invented, unreadable text. The same request described in detail gave the market, the stalls and the title alone.

## Workflow

1. **Check that it is a creation.** Otherwise switch to `flux3-klein`.
2. **If a LoRA is requested**, run `--info` to see the available ones and their notes.
3. **Pick the size** in the table.
4. **Write the prompt in English** following "Writing the prompt".
5. **Run the script** with a command timeout of at least 10 minutes.
6. **Open the image** and compare it with the request.
7. **Fix if needed**, then answer with the path, the seed, the prompt and what you checked.

## Running a generation

Run `scripts/generate.py` from this skill's directory. The prompt goes through standard input, so there is no quote to escape.

```bash
python3 <skill dir>/scripts/generate.py --width 1024 --height 1024 <<'EOF'
Full-color outdoor photograph of ...
EOF
```

The script prints `Image saved: <path> (size, seed, duration)`.

| Option | Rule |
|---|---|
| `--width`, `--height` | Multiples of 16. Above about 1.1 million pixels, the script reduces the size and says so. |
| `--seed` | Leave out for a new image: the script draws a random one and prints it. Add `--seed N` only to make an image again or to compare two prompts. |
| `--lora NAME[:WEIGHT]` | A LoRA from the LoRA folder, repeatable. See "Using a LoRA". |
| `--out` | PNG file path, if the user wants a precise location. |
| `--info` | Shows the model files and the available LoRAs, without generating. |

The script already sets the model's values: 8 steps, CFG 1, euler. Do not change them.

| Use | `--width` × `--height` | Example duration (integrated GPU, Q4 model) |
|---|---|---|
| Draft | 512 × 512 | 35 s |
| Medium portrait | 640 × 960 | 1 min 20 |
| Final square | 1024 × 1024 | 2 min 15 |
| Final portrait | 832 × 1216 | about 2 min 15 |
| Final landscape | 1216 × 832 | about 2 min 15 |
| Wide 16:9 | 1344 × 768 | about 2 min 15 |

Duration follows the number of pixels. To tune a prompt, work in draft or medium size, then make the image again in final size.

**Command timeout**: many tools cut a command after 2 minutes. Ask for at least 10 minutes, or run the command in the background. One generation at a time: the script makes the next one wait.

## Writing the prompt

A single paragraph in **English**, **80 to 250 words**, in full sentences. You do what the model's official enrichment tool does:

1. **Lock the essential**: subject, number, action, state, colors and texts requested. None of it changes.
2. **Announce the medium** from the first words: `Full-color outdoor photograph`, `Poster illustration`, `Watercolor painting`...
3. **Add what makes the scene concrete**: composition and framing, light (source, direction, temperature), materials, color palette, planes (foreground, middle, background).
4. **Handle text separately**: see below.

Rules that matter:

- **Concrete and objective.** No metaphor, no emotional vocabulary: `warm lamplight on worn oak`, not `a magical cozy atmosphere`.
- **No tags**: no `8K`, `masterpiece` or `best quality`.
- **Say what you want to see.** There is no negative prompt: it is ignored at CFG 1. Write `sharp focus`, not `no blur`.
- **One style.** `photorealistic cartoon` contradicts itself.
- **Three to five strong visual ideas**, not twenty: beyond that, details get lost.
- **People**: give age, hair, clothes, build. A lone word like `CEO` or `model` always brings the same typical face.
- **Only what a still image can show.** No sound, smell or sequence in time.
- **Keep everything the user asked for**, and complete with what the scene implies, without adding a new main subject.

**Text in the image** is a strength of the model, in English and Chinese according to its authors; accented French capitals came out right in tests.

- Write the text word for word, in double quotes, in its language.
- Give the position, size, font and color.
- Describe **all** the wanted text, and nothing else in quotes. Without a precise instruction, the model fills a poster with invented text.
- Proofread the result letter by letter.

**Request:** "a bakery with a sign reading Chez Marie"

**Prompt:** `Full-color outdoor photograph of a small bakery storefront on a narrow cobbled street in the early morning, seen straight on at eye level. The wooden facade is painted deep forest green. Centered above the window, a long green signboard carries the words "CHEZ MARIE" in large gold serif capitals. Baguettes and round loaves fill the window on the left, a glazed door stands half open on the right, and a black bicycle leans against the wall under the window. Warm light glows from inside onto damp cobblestones, against the cool grey daylight of the street. Pale stone walls and two tall windows fill the top of the frame.`

A very similar prompt, with another name, gave the exact sign.

## Getting variants

Changing the seed changes the image very little: a known weakness of this model, confirmed in tests (same cat, same pose, framing barely shifted). For a real variant, **change the prompt**: angle, distance, pose, time, light, setting. Keep the seed to judge the effect of a wording change.

## Using a LoRA

A LoRA is a small file that adds a style, a character or an object to the model. `--info` prints the LoRA folder; it holds `.safetensors` files.

First, **list what exists**:

```bash
python3 <skill dir>/scripts/generate.py --info
```

Each line gives the LoRA name, then its notes: the content of the neighboring `NAME.txt` file if there is one, and the trigger word read from the file. If the requested LoRA is not in the list, say so: do not invent one.

**Then put the LoRA's trigger word in the prompt**, if it has one. Without it, many LoRAs have no effect. If the notes do not give it, ask the user.

**Finally, add `--lora NAME:WEIGHT`** to the command. In this example, the `watercolor` LoRA and its trigger word `wtrc style` are made up:

```bash
python3 <skill dir>/scripts/generate.py --lora watercolor:0.8 --width 832 --height 1216 <<'EOF'
wtrc style, watercolor painting of ...
EOF
```

| Weight | Effect |
|---|---|
| 0.4 to 0.6 | Light |
| 0.7 to 1.0 | Clear. Start at 0.8, the default. |
| Above 1 | May overwhelm the model: burnt or distorted image |

- **Damaged or overdone image**: lower the weight in steps of 0.2. Some LoRAs only hold at a very low weight.
- **No effect**: check the trigger word, then raise the weight.
- **Several LoRAs**: repeat `--lora`, and lower each one (for example 0.6 and 0.6). The more there are, the less stable the result.
- **The LoRA must be made for Z-Image or Z-Image-Turbo.** A FLUX or SDXL LoRA does not work. The script shows how many tensors were applied: zero, or an error, means the file does not fit.
- Loading a LoRA slightly changes the image even at zero effect. To judge a LoRA, compare two weights, not "with" against "without".

Test status: loading and applying a LoRA was checked with synthetic files (60 tensors out of 60 applied, no slowdown). No real style LoRA has been tried yet.

## Check, then fix

Open the file with your file reading tool and compare it with the request: subjects, number, positions, text letter by letter. If you cannot see the image, say so instead of claiming it is good.

| Problem | Fix |
|---|---|
| Generic result | Add materials, light, framing and planes |
| Extra or invented text | Describe all the wanted text and its place; end with the only expected text |
| Wrong text | Shorter text, larger letters, larger image |
| Missing element | Give it its own sentence with its position, and drop secondary details |
| Variants too similar | Change the prompt, not the seed |
| Typical face or figure | Specify age, features, clothes |
| Damaged image with a LoRA | Lower the weight |
| Crash or memory error | Smaller size |

Change one thing at a time, with the same seed. After 3 attempts without progress, show the best one and say what blocks.

In your answer, give the file path, the seed, the full prompt, the LoRAs and their weights, and one line on what you checked.

## Setup

The script needs `sd-cli` from [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp) and the model files. If `--info` reports a missing file, give the user the variable to set and stop.

| Variable | Default |
|---|---|
| `SD_CLI` | `sd-cli` found on the `PATH` |
| `ZIMAGE_DIR` | `~/models/z-image-turbo`, holding `ae.safetensors` (FLUX.1 VAE) |
| `ZIMAGE_MODEL` | `z_image_turbo_q4_k_m.gguf` in `ZIMAGE_DIR` |
| `ZIMAGE_LLM` | `qwen_3_4b.safetensors` in `ZIMAGE_DIR` |
| `ZIMAGE_LORA_DIR` | `loras/` in `ZIMAGE_DIR` |
| `ZIMAGE_OUT` | `~/Pictures/z-image` |

## Good to know

- Apache 2.0 license.
- The model is not a source of facts: maps, diagrams and figures will be invented.

Sources: [model card](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo), [official enrichment instructions](https://huggingface.co/spaces/Tongyi-MAI/Z-Image-Turbo/raw/main/pe.py), [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp/blob/master/docs/models/z_image.md), [fal.ai guide](https://fal.ai/learn/devs/z-image-turbo-prompt-guide). The 80 to 250 word length and the LoRA weights come from third-party guides; durations and observations come from tests on one machine.
