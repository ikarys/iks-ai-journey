---
name: image-prompt
description: Write the prompt of a picture so that it shows what the user asked for, in any style (photograph, anime, manga, comics, science fiction, retro-futurism). Use before every new picture made with an image model (draw).
---

# Write the prompt of a picture

The image model draws the things it is told of. The name of a style or of a film changes little, and a first draft
always falls back on the most common picture of it. So never draw from the first draft.

1. Write a draft in English, one paragraph: medium (realistic when the user names none), framing, subject, place, light.
   Everything the user asked for is in it: place, hour, weather, people. A page of manga or of comics is one picture:
   describe all its panels in the same draft.
2. Have it read again by a fresh eye, from the folder of this skill. The request is in the words of the
   user, the URL is the one of the local model server (with `/v1`), from the local environment file:

   ```sh
   python3 <skill dir>/refine.py --url <URL> "<request>" "<draft>"
   ```

   Without a local model server, do it yourself, with the rules of `ASK` in `refine.py`.
3. Call `draw`, or the image tool you have, with what it prints, as it is. For a narrow or tall place, give a height larger than the width.
4. Look at the picture. When something the user asked for is missing, correct the prompt and draw once more.

To change a picture that exists, skip all this: give it in `from` and say only what changes.
