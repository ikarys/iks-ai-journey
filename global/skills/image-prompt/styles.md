# Styles for FLUX.3 Klein

## LoRAs

One at a time. The realistic one goes with every photograph and film still; the others only with the style they name.
Any other drawing, a logo or a poster goes without.

| Style | File | Strength | Words to add | Licence |
| --- | --- | --- | --- | --- |
| Franco-Belgian comics, clear line | [clear-line.safetensors](https://huggingface.co/SketchyAI/tintin-flux3-klein-LoRA), 321 MB | 0.85 | In the tintin_comic style. | FLUX Kommunity |
| impressionist oil painting | [monet.safetensors](https://huggingface.co/pjecuacion/flux3-klein-mnt-oil-monet-lora), 80 MB | 1.0 | In the mnt_oil style. | FLUX Kommunity |
| anime of the 1990s | [gits95.safetensors](https://civitai.com/models/3034851?modelVersionId=3448290), 157 MB | 1.0 | In the gits95 style. | see the page |
| dark fairy tale anime (a plain Studio Ghibli request is sunnier: no LoRA) | [dark-ghibli.safetensors](https://civitai.com/models/1349631?modelVersionId=3424366), 157 MB | 1.0 | In the Studio Ghibli Dark Fairytale style. | see the page |
| 1990s snapshot on film, with a flash | [retro-film.safetensors](https://civitai.com/models/3083822?modelVersionId=3517358), 157 MB | 1.0 | In the retrofilm style. | non-commercial |
| realistic: photograph or still of a film | [rebelreal.safetensors](https://civitai.com/models/2181922?modelVersionId=3522065), 157 MB | 0.6 | none | free, no credit needed |

To use one, put this after the first sentence of the prompt, then the words to add:

```text
<sd_cpp_extra_args>{"lora": [{"path": "<folder>/<file>", "multiplier": <strength>}]}</sd_cpp_extra_args>
```

The path is the full one. Run these two commands as they are: the first gives the folder, the second the files in it.
The address is the usual one of llama-swap; take another only if your instructions name one.

```sh
curl -s http://127.0.0.1:9292/running | grep -oE -- '--lora-model-dir [^ ]+'
curl -s http://127.0.0.1:9292/upstream/flux3_klein/sdapi/v1/loras
```

The error "file model read denied" means that another model draws: take the LoRA out and draw again.
A file that is not there: draw without it, then give the user its link, size and licence. Never download it unasked.

## Ink and orange

No LoRA: open the prompt with these words, then describe the scene in a few things only.

Graphic version, the default:

> Gritty graphic-novel ink illustration in three flat colours only: solid black, burnt orange and dirty off-white.
> More than half of the picture is pure solid black. Shapes are carved out of the black by hard-edged light, with no
> outline on the shadow side, no gradient and no grey modelling; edges are rough dry-brush strokes, short nervous
> hatching, ink splatter and white specks, like a worn screen print.

Misty version, when the user asks for smoke or mist:

> Dark graphic-novel ink frame that looks like a film shot posterised into ink: realistic proportions and realistic
> side lighting, cut into jagged patches of solid black, amber orange and dirty bone white. Most of the picture is
> lost in solid black. Forms have no outline: they appear only where a hard light hits them, as broken, torn,
> irregular patches with ragged dry-brush edges, scratches and cross-hatching. Behind them, a dim haze of smoky olive
> brown fades into black, with floating dust specks, ink splatter and dirty worn texture. The amber goes from bright
> orange near the light to dark rust, then black.
