# Placement with boxes (FLUX.3 Klein)

Format documented by BFL and checked on this model for creation: with the example below, the bottle, the stone and the text landed exactly in their boxes, and moving a box moved the object. Editing with boxes has not been tried: if the result is bad, go back to a prose instruction.

## Common rules

- The `prompt` field holds, on a single line: the description, a space, then **one** JSON array.
- A box is written `[y_min, x_min, y_max, x_max]`: **vertical first**, as integers from 0 to 1000, from the top left corner.
- The grid is stretched over the image. For an object of width/height ratio `a`, the x extent equals `y extent × a × height / width`.
- No coordinates in the description itself.
- Boxes guide the composition without cropping the content. A tiny box (about 40 × 25 px) is often ignored.
- Leave a small margin around texts.

## Creation

Each row has the keys `id`, `bbox`, `desc`. The description cites each `id` once in angle brackets, and cites no other.

- `id`: name + number (`person_1`, `lamp_2`); for a text, `En_Text_1`, `Fr_Text_1`.
- `desc`: look only, no position. For a text, the exact words in quotes and the typography.
- One row per object or text block, none for style or light.

```text
Full-color studio photograph of a perfume bottle <bottle_1> standing on a block of rough grey stone <stone_1> against a plain sand-colored wall, lit by one soft light from the upper left. Above the bottle, a line of lettering <Fr_Text_1> is printed on the wall. [{"id": "bottle_1", "bbox": [330, 400, 760, 600], "desc": "A square clear glass perfume bottle with pale amber liquid and a black cylindrical cap."}, {"id": "stone_1", "bbox": [750, 250, 1000, 750], "desc": "A rough block of grey stone with a flat top and chipped edges."}, {"id": "Fr_Text_1", "bbox": [110, 250, 210, 750], "desc": "The text \"PREMIER MATIN\" in thin black sans-serif capitals, centered."}]
```

## Editing

Here the images are named `<ref_image_0>`, `<ref_image_1>`... **starting at 0**, unlike prose edits, which say `the first image`.

Each row has the keys `id`, `from`, `src_bbox`, `tgt_bbox`, `desc`.

| Case | `from` | `src_bbox` | `tgt_bbox` |
|---|---|---|---|
| Element moved or changed | `ref_image_N` | original box | wanted box |
| Element removed | `ref_image_N` | original box | `null` |
| New element | `target` | `null` | wanted box |

```text
Move the ceramic lamp <lamp_1> from the right end to the left end of the sideboard in <ref_image_0>, and let its warm light fall on the wall behind it. Everything else stays identical to the source. [{"id": "lamp_1", "from": "ref_image_0", "src_bbox": [300, 700, 620, 820], "tgt_bbox": [300, 180, 620, 300], "desc": "A white ceramic table lamp with a round base and a cream linen shade."}]
```

Read the original boxes by looking at the image. Without visual access to the image, do not use this format for an edit.

Source: [`t2i_bbox` and `i2i_bbox` instructions of the BFL upsampler](https://huggingface.co/black-forest-labs/flux-3-image-klein-pup).
