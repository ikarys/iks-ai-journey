---
name: flux3-klein
description: Load BEFORE writing any image prompt or calling an image tool, whenever the user wants to create, imagine, retouch or combine an image, poster, illustration, logo, photo or visual without naming a model, or mentions FLUX.3, flux3, klein v3 or klein on Hominfer, even if they only ask for the prompt or the settings. Default skill for images when the "hominfer-klein" MCP server is available. Holds the rules of FLUX.3 Klein, which cannot be guessed - English prompt of 100 to 350 words, limited sizes, editing, placement. For local FLUX.2 klein 4B use flux2-klein.
---

# FLUX.3 Klein, on Hominfer

This model was trained on long scene descriptions. At Black Forest Labs a second model, the "upsampler", turns the request into a full description before generation. **Hominfer runs stable-diffusion.cpp, which has no upsampler: you play that role.** Never send the user's raw request.

Observed: the raw request "a poster for a Christmas market with the text MARCHÉ DE NOËL" (sent in French) gave an unrelated monument and unreadable text. The same request rewritten with this skill gave the market, the stalls and the exact text.

If the user does not give a version, this skill is the default. If no Klein model is `ready`, switch to `flux2-klein` and say so.

## Workflow

1. **Understand the request**: creation (`generate_image`) or change to existing images (`edit_image`)?
2. **Pick the format** in the size table.
3. **Write the prompt in English** following the creation or the edit section.
4. **Call the tool** with the prompt, the size and a seed.
5. **Look at the image** and compare it with the request.
6. **Fix if needed**, then answer with the file path, the seed and the prompt.

## Calling the model

Tools of the `hominfer-klein` MCP server (the prefix varies by application):

- `list_klein_models`: models and state (`ready` or `stopped`)
- `generate_image`: `prompt`, `width`, `height`, `seed`, `model`
- `edit_image`: `prompt`, `images` (absolute paths), `width`, `height`, `seed`, `model`

Hominfer already sets the values of the distilled model: 16 steps, CFG 1, euler. Do not try to change them.

| Parameter | Rule |
|---|---|
| Size | 256 to 1536 per side, rounded to a multiple of 16. See the formats below. |
| Size when editing | Without `width` **and** `height`, keeps the first image's proportions but brings its long side to 1024. To keep a larger image (for example 1024 × 1536), pass its dimensions. |
| Reference images | Absolute file paths, 3 at most with this server (the model accepts 10); the rest are silently ignored. Without a path, ask the user. |
| Seed | Always pass one. New image: a random number, not 42 out of habit, or a repeated request returns the same image. Comparing two prompts: the same seed. |
| `model` | Leave out: the running model is found automatically. |

| Format | `width` × `height` | For |
|---|---|---|
| Portrait | 1024 × 1536 | Poster, full-length character, cover |
| Landscape | 1536 × 1024 | Scene, scenery, classic photo |
| Square | 1024 × 1024 | Object, tight portrait, icon |
| Wide 16:9 | 1536 × 864 | Banner, wallpaper |

Pick the format before writing, since the composition depends on it: a wide image spreads sideways, a tall one stacks.

The tool returns the path of the saved image. If the model is stopped, ask the user to start it in Hominfer: other models share that GPU.

If the MCP tools are not available, call the same server from the shell, with the server path and the launcher URL given by the local environment file:

```bash
python3 <hominfer-klein MCP server> <launcher URL> <<'EOF'
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"generate_image","arguments":{"prompt":"...","width":1024,"height":1024,"seed":1}}}
EOF
```

The JSON request must fit on one line, and every double quote inside the prompt is written `\"`. Allow a command timeout of at least 330 s.

## Writing a creation prompt

A single paragraph in **English**, **100 to 350 words**. No list, no Markdown, no JSON. In this order:

1. **Medium and style**, from the first words: `Full-color outdoor photograph`, `Studio photograph`, `Watercolor illustration`... For a photo, write `photograph`; `photorealistic` suggests a 3D render.
2. **Scene, light, shot**: place, time, source and direction of the light, camera height and distance.
3. **Subjects, one by one**: colors, materials, state, action. For a person in the foreground: approximate age, skin tone, hair, clothes.
4. **Background**, shorter (about a sixth of the text): shapes and colors.

Rules that matter:

- **Place each element in the frame**: `On the left, ...`, `in the lower foreground, ...`, `behind her, ...`
- **Keep everything the user asked for** (numbers, colors, positions, texts) without replacing anything. Settle open points with one concrete choice, without "perhaps" or alternatives.
- **Complete with what the scene implies** (setting, objects, light), but add no new main subject: it would compete with the one requested.
- **Only what a still image can show.** No movement over time, sound, smell or thought: `eyes closed, curled into a ball`, not `breathing slowly`.
- **Describe what is present, never what is absent.** `an empty beach`, not `no people`. There is no useful negative prompt at CFG 1.
- **Visible facts, not judgments.** Replace `beautiful, cozy, stunning` with what produces the effect: `warm lamplight on worn oak`. No `masterpiece` or `8k`, no closing mood sentence.
- **Do not write** `this image shows`, the ratio or the size.
- **A few ordinary details** (scratch, fold, fallen leaf) make a photo believable.
- **Text in the image**: word for word, in double quotes, in its original language with its accents, with font, color, size and position. Quote only the wanted text: any other quoted text may appear too.
- **Exact color**: attach the hex code to a single object, `a door painted #2E5E4E`.
- **Quantities**: describe one by one up to about ten elements; beyond that, give the exact number and the arrangement.
- Do not invent a brand or a name.

**Request:** "a bakery with a sign reading Chez Marie"

**Prompt:** `Full-color outdoor photograph of a small bakery storefront on a narrow cobbled street in the early morning, seen straight on from across the street at eye level. Cool blue daylight fills the street, while warm tungsten light glows from inside the shop and spills onto the damp stones. The wooden facade is painted deep forest green, with slightly chipped paint near the ground. Centered above the window, a long green signboard carries the words "CHEZ MARIE" in large gold serif capitals. On the left, a wide window shows two wooden shelves: round country loaves dusted with flour on the upper one, golden baguettes standing in wicker baskets on the lower one. On the right, a glazed door with a worn brass handle stands half open, showing a strip of checkered floor. In the lower foreground, a black bicycle leans against the wall under the window, a canvas bag hanging from its handlebar. Above the shop, pale stone walls and closed grey shutters fill the top of the frame.`

## Writing an edit prompt

A single paragraph in English, **50 to 150 words**, describing **the change and not the whole scene**:

1. an imperative verb and a target recognizable by its look;
2. the final state: color, size, material, pose;
3. the consequences: shadows, reflections, perspective, what fills an emptied area;
4. **one** closing preservation clause.

`Replace the red umbrella held by the woman on the left with a closed, dark navy umbrella with a curved wooden handle, held at her side. Reveal the grey stone wall and the shop window that the open umbrella was covering, continuing their existing pattern. Let the overcast daylight fall evenly on her hair and shoulders, and remove the umbrella's reflection from the wet pavement. Everything else in the image, including her face, coat and pose, stays unchanged.`

A simple retouch (changing a color) also works with a short instruction. Points 2 and 3 are there to control the result: without them, the model picks the shade, reflections and lighting alone.

Depending on the case:

- **Whole image**: state the scope, `Convert the entire image into a pencil drawing ...`, then say where the main elements stay.
- **Text to replace**: old and new text in quotes, and `matching the original font, size and color`.
- **Several images**: call them `the first image`, `the second image`, in the order of `images`. Put the base image first, since it sets the format. Start with `Create a photograph of ...` or `Create an illustration of ...`, and say what comes from each and what is new. Use every image provided.

`Create a full-color illustration of the Christmas market from the first image, with the ginger cat from the second image sleeping curled up on the green counter of the stall on the right, next to the brass kettle. Take the cat's fur color, stripes and pose from the second image, and keep the market, the falling snow and the painted style of the first image. The rest of the first image stays unchanged.`

Always name the content along with the rank (`the ginger cat from the second image`): the model relies mostly on that content.

Look at the reference images before writing: you must name what is really there. If you cannot see them, ask the user for a short description.

## Precise placement

If the user wants exact positions (poster, layout, several texts), the model accepts boxes as JSON after the description. Then read [references/layout.md](references/layout.md).

## Check, then fix

The tool returns the file path. Open that file with your file reading tool and compare it with the request before calling it a success: subjects, number, positions, text letter by letter, parts meant to stay identical. If you cannot see the image, say so instead of claiming it is good.

| Problem | Fix |
|---|---|
| Generic result | Prompt too short: add materials, light and positions |
| Element missing or misplaced | Give it its own sentence with its position, or switch to boxes |
| The edit spills over | Describe the target more precisely, one change per pass |
| The edit changes nothing | Start with the verb and detail the final state |
| Wrong text | Fewer words, larger letters, another seed |
| Broken anatomy | Another seed, simpler pose, subject larger in the frame |
| Drift after several edits | Restart from the original with one combined instruction |

Change one thing at a time, with the same seed. After 3 attempts without progress, show the best one and say what blocks.

In your answer, give the file path, the seed and the full prompt, so the image can be made again. Add one line on what you checked in the image and on any remaining gap with the request.

## Good to know

- FLUX Kommunity license: free non-commercial use; commercial use of the images reserved to organizations under US$5M of yearly revenue. Check the full license before professional use.
- The model is not a source of facts, and an edit can alter areas nobody asked about.
- LoRA: training is done on the *Base* version. The MCP server does not load LoRAs.

Sources: [BFL documentation](https://docs.bfl.ml/flux_3/flux3_image_klein.md), [model card](https://huggingface.co/black-forest-labs/flux-3-image-klein), [upsampler instructions](https://huggingface.co/black-forest-labs/flux-3-image-klein-pup), [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp/blob/master/docs/models/flux3.md). The fix table comes mostly from usage, not from BFL.
