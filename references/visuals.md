# Visuals: directions, consistency, layers and clips

## Step 3: art directions

Make 2-3 directions. Each is **one key frame** (the hook or reveal beat, 16:9) plus a palette (3 colours: one owns the page, one is rare) and a type pair (one display face with character, one quiet reading face; check it has Hebrew if the story does). Write them in `directions.json` and show `board.py --directions` as one picture.

Directions must differ in idea, not just colour: e.g. "editorial still life, morning light" vs "night city, neon reflections" vs "paper-cut diorama". Use the `taste-skill` to find the idea in the subject first.

Engine: GPT Image 2.5 (default, best for product realism and painterly worlds). Nano Banana 3 (`--engine nb3`) is the option: cheaper at 2K, strong text and many references. Key frames at `medium` quality are enough to choose.

If the member brought a product photo, pass it as a reference (`"refs": ["brand/product.png"]`) so every direction shows the real object.

## Step 4: one world across beats

Consistency comes from references, not from repeating adjectives.

- Put the **chosen key frame** (and the product photo, if any) in the manifest's top-level `refs`: they go with every picture.
- Keep one `style` line for the whole set: palette, light, lens, materials, "no text, no logos, no watermark".
- For a character or a product that must match exactly, add a close-up of it as a second reference. Nano Banana 3 takes up to 14 references.
- Each beat prompt says only what is new: the place, the moment, the framing, where the empty space for the text is ("empty sky in the upper left third for a headline").
- Leave **calm space for the words**. Text never sits on the focal point.
- Sizes: wide beats `2048x1152`. A `steps` picture is portrait `1536x1920`. If the phone crop of a beat loses the subject, make a dedicated vertical `1152x2048` with the wide one as reference and set `"phone": {"image": "hook_v.png"}`.

Show `board.py --story` after the set is made. Re-make only the weak ones (`--only name --force`).

## Layer splits (only where depth helps)

One or two beats at most, usually the problem/world beat. `split_layers.py` with type `layers` (Nano Banana 3, one call) returns a clean filled background plus a transparent layer per named element, all in place. Name each plane in the prompt; group small things. Look at the layers stacked before building: a moved edge shows up as a halo.

In `story.json`: `"scene": "layers", "layers": ["problem_layer0.png", "problem_layer1.png"], "depth": [0.2, 1]` (0 = far and slow, 1 = near and fast). The phone moves only the back and the front layer.

## Clips (only beats that need motion)

Usually the turn beat, sometimes the reveal. 4-6 seconds, first frame = the approved beat picture, locked or slow camera, one action. Always price first:

```bash
python scripts/animate.py --image assets/turn.png --prompt "..." --duration 5 --model seedance-2.6 --name turn --out clips
# shows the price, sends nothing; after a yes, the same command + --yes
```

| Model | When | About, 5 s on Pika (Dec 2026) |
|---|---|---|
| `seedance-2.6-flash` 720p | draft, or a simple motion | $0.35 |
| `seedance-2.6` 720p | the final for most stories | $1.30 |
| `kling-4.5` 480p/1080p | first + last frame, faces | $0.33 / $1.23 |

The runner picks the cheapest connected provider (Pika, fal or Higgsfield). Use the `seedance-2-prompt-engineer` skill for the prompt if installed. A clip meant to loop (plays on enter) can go through `make_loop.py`; a clip scrubbed by scroll does not need to loop. Scrubbed clips read best when the motion is one continuous move (a pour, a rotation, a camera push).
