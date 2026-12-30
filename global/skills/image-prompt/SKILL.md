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
2. Have it read again by a fresh eye: run this command as it is, there is nothing to look up first. The request is in
   the words of the user. The URL is the one of the local model server (with `/v1`), which your instructions give; never
   look for it in a `.env` file:

   ```sh
   python3 <skill dir>/refine.py --url <URL> "<request>" "<draft>"
   ```

   It takes 20 to 90 seconds: put no shorter time limit on it.
   Without a local model server, do it yourself, with the rules of `ASK` in `refine.py`.
   It takes care of everything, the style included: when the user asks for a style it knows, it adds the right words or
   the right LoRA (a small file that teaches the image model one style).
   Add `--no-lora` when the image model is not FLUX.3 Klein.
3. Call `draw`, or the image tool you have, with the whole prompt it prints, from the first word to the last character. The
   block `<sd_cpp_extra_args>...</sd_cpp_extra_args>` in its middle is part of it: it turns the LoRA on, and without it
   the style is lost. For a narrow or tall place, give a height larger than the width.
4. Look at the picture. When something the user asked for is missing, correct the prompt and draw once more.
5. When it printed a paragraph `FOR THE USER`, leave that out of the prompt. After the picture, tell the user which LoRA
   could help, and copy its link (`https://...`), its size and its licence. Never download it yourself unless asked.
