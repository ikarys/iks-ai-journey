---
name: image-prompt
description: Write the prompt of a picture so that it shows what the user asked for, in any style (photograph, anime, manga, comics, science fiction, retro-futurism). Use before every new picture made with an image model (draw).
---

# Write the prompt of a picture

You know the subject: write the prompt yourself and trust your eye. These are advice, not a form to fill.

- **The user already wrote a full prompt**: use it as it is. Only take out what is said to you and not to the image
  model ("use Klein", "search the web first").
- **Otherwise**, one or two paragraphs in English: the medium, the view, the place, who is there and what they do, the
  light. Realistic, a photograph or the still of a film, unless the user asks for a drawing. With FLUX.3 Klein, a
  realistic picture takes the realistic LoRA: read `styles.md` first, it says how.
- The image model draws the things it is told of. The name of a film or of a style changes little: describe what makes
  that world recognisable, with its own buildings, objects and clothes.
- People are caught in the middle of something. A trade shows in the clothes, the tools and the gesture.
- What the user says wins. Someone alone stays alone. Add nothing that changes the scene.
- Say what is there, never what is not. Put the text of a sign in double quotes, a few words at most.
- A page of manga or of comics is one picture: say how many panels, and what each one shows.
- "The same picture as a manga" (or any change from a photograph to a drawing): draw it again from the full text, with
  the new medium first, and without the photograph as a source. Started from the photograph, the picture
  stays a photograph with drawn parts. The details will differ: say so. Keep a picture as the source to change a part
  of it.
- A narrow or tall place wants a height larger than the width.

Then draw, and look at the picture. When it is not what the user asked for, say so, correct the prompt and draw once
more.

## Styles

`styles.md`, next to this file, has tested words and LoRAs (small files that teach the image model one style) for
FLUX.3 Klein. Read it for every realistic picture, and when the user asks for one of these: Franco-Belgian comics,
impressionist painting, 1990s anime, dark fairy tale anime, 1990s flash photograph, ink and orange.
