---
name: image-prompt
description: Write the prompt of a picture so that it shows what the user asked for, in any style (photograph, anime, manga, comics, poster), or change an existing picture. Use before every picture made or retouched with an image model (draw, FLUX.3 Klein, Krea 2, Ming-Image, Ideogram, Anima), unless the user names a model that has its own skill.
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
- Several people: give each one their own age, clothes with their colour, posture, direction and gesture, those of the
  background too. "Passers-by" or "other guests" alone gives copies of the main person, all in the same pose. "An old man sleeps with his head on his
  arms, two hikers lean over a map, a woman seen from the back warms her hands" gives a real room. Four or five people
  described are enough.
- People belong to the place. Image models light them as in a studio and put the place behind them like a backdrop, in
  drawings as in photographs. Name the one light of the place and its side, and say that it falls on the people and on
  the things around them alike, where their shadows lie, and what passes in front of them (grass, a crate, the rain).
  Keep the colour faint: "tinted green" gives a green face. Relighting a finished picture changes almost nothing: draw
  it again.
- What the user says wins. Someone alone stays alone. Add nothing that changes the scene.
- Say what is there, never what is not. Put the text of a sign in double quotes, a few words at most, in its own
  language, and check it letter by letter in the picture.
- A page of manga or of comics is one picture: say how many panels, and what each one shows.
- "The same picture as a manga" (or any change from a photograph to a drawing): draw it again from the full text, with
  the new medium first, and without the photograph as a source. Started from the photograph, the picture
  stays a photograph with drawn parts. The details will differ: say so. Keep a picture as the source to change a part
  of it.
- A narrow or tall place wants a height larger than the width. FLUX.3 Klein takes 256 to 1536 pixels per side, in
  multiples of 16.

Then draw, and look at the picture. With people in it, count the heads, arms, hands, legs and feet, and follow each arm
to its hand, above all where two bodies touch. When it is not what the user asked for, say so, correct the prompt and draw once
more.

## People in anime, manga, manhwa and comics

- The medium first, with its line and its colours: "Black and white Japanese manga panel, ink and screentones",
  "American superhero comic book art, bold ink lines, flat colours".
- The pose body part by body part: which knee is bent, where the weight is, what each hand holds or touches, where the
  head turns. "Both hands grip the handle of the sword raised over her right shoulder, front knee bent, back leg
  stretched behind her" works; "a dynamic pose" does not say anything.
- Two people who touch: who is in front, who carries whom, which hand holds which sleeve. Only one contact at a time, and
  say that the rest stays clear: "her glove lands on the ribs; the missed punch passes in the empty air above her head,
  with a clear gap". Without the gap, the arms melted together.
- Two hands each: two things to hold at most, at one single instant. A pole and a letter held "with both hands", or
  coins, a fan and the skewer just bought, give a third hand. Paying and receiving are two moments: choose one. Before
  you draw, count what each person holds.
- Clothes one by one, with their cut, their fabric and what the movement does to them.
- Full body: say "full body in frame", and take a height larger than the width for one or two people standing.
- Describe the face and its expression. A face only said to be "in the shade" can come out empty.

The image model matters more than the words here: `models.md`, next to this file, says which one to take. Read it when
you can choose the model, or when bodies come out wrong.

## Change an existing picture

Look at it first, then describe the change and not the scene: what to change, recognisable by its look, what it becomes
(colour, material, pose), and what shows in its place when something goes away. End with what must stay as it is.

> Replace the red umbrella held by the woman on the left with a closed navy umbrella held at her side, and show the grey
> stone wall that it was hiding. Everything else, including her face and her coat, stays unchanged.

- Several pictures: "the first image", "the second image", each with its content ("the ginger cat from the second
  image"). The one that gives the format comes first.
- After several changes the picture drifts: start again from the original, with one instruction for all of them.

For exact positions (a poster, a layout, several texts), read `placement.md`, next to this file.

## Styles

`styles.md`, next to this file, has tested words and LoRAs (small files that teach the image model one style) for
FLUX.3 Klein, and for it only: with another model, draw without them. Read it for every realistic picture, and when the user asks for one of these: Franco-Belgian comics,
impressionist painting, 1990s anime, dark fairy tale anime, 1990s flash photograph, ink and orange.
