# Which image model

Compared on 2026-12-30 with the same six prompts, two tries each: a leap with a sword, a judo throw, a crouched landing,
someone tying their shoes next to someone standing, a couple under an umbrella, a violinist.

| Model | Bodies, hands, clothes | Good for | Mind |
| --- | --- | --- | --- |
| `krea2_turbo` | very good: hands right, both throws right | anime, manga, US comics with a truly drawn line, two people who fight or hold each other, posters, everyday photographs | two tries look alike: change the prompt, not only the seed; one object may come twice (a second sword) |
| `ming_image` | very good: hands right, one throw right and one where an arm is lost behind the jacket | manhwa and recent anime, clothes and gestures followed to the letter | sometimes a black border around the picture |
| `ideogram46` | very good, but a foot in place of a hand in one throw out of two | clean anime and manga line, ordinary photographs | duller |
| `flux3_klein` | good for one person or a couple, wrong in the throws | changing an existing picture, the styles of `styles.md`; the only one that runs next to Glimmer | a pale line around people at night: name the light that falls on them |
| `anima` | the most hand-drawn line and the strongest foreshortening, but bodies in contact melt together | one character alone | see below |

The user's choice wins. When you can name the model, take it from this table. When you cannot (the `draw` tool of
Fennec uses the one of its settings), draw with what is there; if the bodies come out wrong twice, tell the user which
model to choose in the settings.

Every model except `flux3_klein` takes the graphics card for itself: the language model comes back by itself on its next
request, a little later. Only `flux3_klein` and `qwen_edit` can start from an existing picture.
Take `flux3_klein`: on the same three changes (a hand to remove, clothes and an object to replace, a tall picture made
wide) it did as well or better, in 10 s against 100 s. `qwen_edit` is a second try when Klein fails.

`anima` reads tags as well as sentences. Open with `masterpiece, best quality, safe`, then how many people
(`1girl, solo`), then a few lowercase tags for the pose and the medium, then the description in sentences. It makes no
photographs.

A LoRA belongs to one model: those of `styles.md` are for `flux3_klein` only. `krea2_turbo` has one that is worth it,
`retro-anime.safetensors` at 1.0, with the words "Purple retro anime style.": it turns the picture violet (the commands
of `styles.md` find its folder, with `krea2_turbo` in the address). A LoRA sent to the wrong model gives the error "file model read denied": take the LoRA out and draw again.
