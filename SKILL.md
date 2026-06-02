---
name: world-forge
description: Forge immersive, cinematic, scroll-driven parallax STORY-WORLDS — a hero, a journey, and a signature interactive centerpiece — from AI-generated assets. Always starts by REFINING the concept with the user (world, hero, centerpiece, palette), then generates layered scenes (GPT Image 2 via Codex), builds a parallax engine, animates hero elements with video (Seedance, or Kling via fal as a fallback), optionally adds 3D (Meshy), and self-grades with a Gemini "jury" QA loop until it scores well. Use when the user wants an awwwards-style immersive scrollytelling website, a "world", a cinematic landing experience, or to bring a hero/creature/place to life on the web.
allowed-tools: Read, Write, Edit, Bash, Glob, AskUserQuestion
---

# World-Forge — cinematic scroll-worlds

Build the kind of immersive, scroll-driven website where you **descend through a world**: a hero, an approach, a signature interactive moment, a reveal, and a hub. Think The Grove (enchanted forest), The Abyss (deep sea), EMBERWING (a girl and her fire dragon). One reusable parallax engine, re-skinned per world, fed by AI-generated art, animated video, and optional 3D — then graded by an AI jury until it's good.

> **The golden rule: do not start generating until you've refined the concept WITH the person.** A world lives or dies on its concept. Spend the first two minutes deciding *what* you're building before you spend tokens making it. The asset generation is the expensive part — get the brief right first.

---

## STEP 0 — Refine with the user (ALWAYS do this first)

Use **AskUserQuestion** to lock the four decisions that shape everything downstream. Offer strong, opinionated options with a recommendation — don't make them write essays.

1. **The world** — where are we? *(volcanic caldera, deep ocean trench, enchanted forest, ancient desert temple, frozen peak, cosmic void, ruined cathedral…)*
2. **The hero / anchor** — who's our eyes? A lone silhouetted figure works best: a keeper, a rider, a wanderer, a diver. Keep them small against the scale. *(Or no hero — a pure place/creature.)*
3. **The signature centerpiece** — the one interactive "wow" moment in the middle act. This is what people remember. *(a giant eye that opens, a portal/doorway you fly through, a relic/book that rotates open, an egg that hatches, a monolith/core that ignites, a gate that unseals.)*
4. **Palette & mood** — one disciplined palette. *(ember/volcanic, glacial/storm, celestial/gold, verdant/ancient, abyssal cyan…)* Make it **distinct** from any sibling worlds you've already built.

### What actually gets great results (steer the user here)

AI image + video models are spectacular at **atmosphere, scale, and mood**, and weak at fine structure and anatomy up close. Lean into their strengths:

- **Worlds that nail it:** volcanic/dragon lairs, deep-sea trenches, enchanted/foggy forests, ancient monuments & temples, cosmic/celestial skies, frozen ranges, brutalist megastructures. Anything with **haze, depth, light, and immense scale**.
- **Heroes that work:** a *tiny silhouette* (hood, cloak, backlit). Silhouettes hide the anatomy weakness and amplify scale. Avoid close-up photoreal human faces (models distort them, and they break video gen — see Animate).
- **Centerpieces that wow:** a dragon **eye** that opens, a glowing **portal**, an **egg** that cracks, a **monolith/core** that ignites, a rotating **relic**. Big, central, symmetrical, glowing — easy to layer-split and animate.
- **Elements that sell motion cheaply:** drifting embers, fireflies, dust motes, fog, lava glow, bioluminescent particles, heat-haze. Add these as procedural CSS/canvas layers between image planes.

Keep the palette **strict** (one dominant + one accent). Cohesion reads as "designed"; rainbow reads as "AI slop".

---

## STEP 1 — Concept & structure (the journey)

A world is **4–6 beats**, longer than a flat 3-act. Map the scroll 0→1 to:

1. **Intro gate** — title card, "Enter" button (locks scroll until clicked).
2. **The approach / ascent** — establish the hero + the scale. Fly *toward* a focal point.
3. **The threshold** — fly *through* it (a cave mouth, a portal). Go to black for spatial continuity — never hard-cut between scenes.
4. **The centerpiece** *(the signature moment)* — the eye opens / the relic ignites / the egg hatches. Make it interactive (tracks cursor) and scroll-driven.
5. **The reveal** — emerge into the payoff scene (the dragon, the city, the bond).
6. **The hub + CTA** — diegetic cards/portals into sub-chapters, then a call to action.

Write the per-beat copy now (headline + one line). Keep it sparse and cinematic.

---

## STEP 2 — Generate the master scenes  →  `scripts/gen_scene.py`

GPT Image 2 (via the Codex CLI) for wide 16:9 scenes, composed with **clear foreground / midground / background separation** so they can be split for parallax.

```bash
python scripts/gen_scene.py --manifest scenes.json
```

`scenes.json` holds a shared `style` (your strict palette + "cinematic concept art, no text, separable depth layers") and a list of `{name, prompt}`. Generate: the approach scene, the centerpiece (e.g. the eye), the reveal scene, and a few hub thumbnails. See `examples/` for real prompts.

> GPT Image 2 honors exact sizes only through the **Codex CLI** (`image_gen.py … --size 2048x1152 --no-augment`), not the built-in tool. The script wraps it.

---

## STEP 3 — Layer-split for parallax  →  `scripts/split_layers.py`

Each scene becomes 2–4 depth planes. Technique: ask GPT Image 2 to **keep only one element and paint the rest flat magenta `#ff00ff`**, then **chroma-key** the magenta to transparency. A separate "reconstruct the background without the foreground" edit fills the back plane.

```bash
python scripts/split_layers.py --manifest splits.json
```

Typical split: `fg` (hero + near rock, transparent) · `portal/focal` (the glow, transparent) · `bg` (reconstructed, opaque). The centerpiece (eye) splits into `iris` (transparent, scales + brightens) + `socket/scales` (opaque) — eyelids and the pupil-dive are done procedurally.

---

## STEP 4 — Build the world  →  `templates/world.html`

Copy `templates/world.html` and re-skin it. It's a self-contained parallax engine:

- A tall scroll track + a `position:sticky` stage. **Never** toggle `overflow` on `html/body` to lock scroll (it breaks sticky) — lock via JS `wheel`/`touchmove` instead.
- Image layers stacked front→back with per-layer `transform` (translate + scale) and `opacity` driven by a single `render(p)` function, `p` = scroll progress 0→1.
- Mouse-parallax (`smx/smy`) and a smoothed scroll (`cur += (target-cur)*k`).
- Procedural particles (embers/dust), a cinematic vignette + color-grade, a thin letterbox.
- The centerpiece mechanic (eye lids part, iris dilates + tracks cursor, dive into the pupil → black → reveal).
- A `window.__render(p, mouseX, mouseY)` hook **(critical — the QA capture drives it)** and `window.__enter()` to skip the intro.

Edit the `CONFIG` block at the top: asset paths, keyframes (camera/scale per beat), and copy. Layer order and timing are commented.

---

## STEP 5 — Animate the hero elements  →  `scripts/animate.py` + `scripts/make_loop.py`

Bring the centerpiece / reveal to life with **image-to-video** (first frame = your generated scene). The dragon breathes fire; the portal swirls; the water drifts.

**Backend priority (auto-detected from your keys):**

| Preference | Tool | Notes |
|---|---|---|
| 1st choice | **Seedance 2.0** (Runware / kie.ai) | Best motion, native audio. `RUNWARE_API_KEY`. The `seedance-make-video` skill is the deluxe path if installed. |
| Fallback | **Kling** via **fal.ai** | `FAL_KEY`. Kling 2.x image-to-video — excellent, widely available. |
| Also fine | Hailuo / Luma / Runway via fal, or any i2v you have | Same first-frame approach. |

```bash
# auto-routes: Seedance if RUNWARE_API_KEY, else Kling via fal
python scripts/animate.py --image assets/reveal_bg.png \
  --prompt "the dragon stays locked in place and breathes fire, embers swirl, camera static" \
  --duration 6 --backend auto
```

Then make it loop seamlessly and wire it in as a `<video autoplay loop muted playsinline>` background layer (poster = the still, as fallback):

```bash
python scripts/make_loop.py --in dragon_fire.mp4 --out dragon_fire_loop.mp4 --mode crossfade
# or --mode pingpong for forward+reverse (great for embers/water, odd for directional fire)
```

**Locked-camera prompts loop best** — keep the subject still, let only fire/embers/water/glow move.

> **Faces:** Seedance's input filter rejects photoreal human faces (use kie.ai's route, or keep heroes as silhouettes). Kling via fal is more permissive but still — silhouettes are the safe, on-style choice.

### Bonus — 3D elements from images  →  Meshy

For a centerpiece that should truly rotate in 3D (a relic, a core, a skull), use **Meshy** image-to-3D to turn a generated still into a `.glb`, then load it with Three.js (`GLTFLoader`) into the stage. `MESHY_API_KEY`. This is a *bonus*, not required — layered 2.5D + a good dive transition reads as 3D for most centerpieces and is far cheaper.

---

## STEP 6 — The QA jury loop  →  `scripts/capture.py` + `scripts/analyze.py`

Don't guess if it's good — **measure it**.

```bash
# 1. capture the LIVE site as a real continuous-motion video (drives window.__render across 0→1)
python scripts/capture.py --url http://localhost:8000/world.html --out motion.mp4 --frames 200

# 2. send it to a Gemini "awwwards jury" for an honest score + ranked fixes
python scripts/analyze.py --video motion.mp4 --brief "EMBERWING: a girl and her fire dragon, ember palette, the eye is the centerpiece…"
```

Then **fix the top 1–3 issues and re-score.** Typical wins the jury rewards: text legibility (scrim behind copy, never over a busy focal point), spatial continuity (fly *through*, don't cross-fade), a living centerpiece (specular glint, cursor-track, animation), visible per-layer parallax, and pacing holds on the awe moments. Score plateaus (~70+) usually mean the remaining gap is generative-asset realism or true WebGL — flag that to the user as a cost decision, don't grind.

Serve locally with `python -m http.server` so the capture and the user can both load it.

---

## Polish playbook — what makes it *perfect* (learned from EMBERWING)

The base flow gets you a world. These details get you an awwwards-grade one. They're all baked into `templates/world.html`:

- **Mobile nav.** The immersive scroll works on phones, but a desktop nav bar (logo + 6 spaced links) does not — it cramps/collides. Ship a **hamburger + full-screen overlay**, mobile-only via `@media (max-width:780px)` (hide the link groups, show the toggle). Desktop untouched.
- **Click-to-play video chapters.** A hub card can open a full-screen **image OR video** — add `vid:'…mp4'` to a chapter in CONFIG and it plays full-screen on click and **previews on hover**. This is how you put a real cinematic (or a person) behind each chapter.
- **Brand logo slot.** Drop the client's logo in `#intro .brandlogo` — it sits on the opening frame and fades out with the intro when they enter. White-on-dark logos read best.
- **Loop rules for video backgrounds (the thing that bites you):**
  1. **Find one complete cycle with video analysis.** Point `scripts/analyze.py` (or a Gemini call) at the raw clip and ask for the exact in/out timestamps of a single cycle that starts and ends in the *same calm/steady state* (e.g. "breath: calm→roar→calm, cut at 9.0s"). Don't eyeball it.
  2. **Prefer a plain hard loop** (`<video loop>`) when those endpoints match — a crossfade blends two different frames and produces a soft **ghost/pulse** that reads as "broken".
  3. Only crossfade when endpoints *don't* match, and keep it short. Trim to the cycle; never include an unfinished action.
  4. **Cache-bust the src** (`?v=N`) whenever you re-export the *same filename* — otherwise the browser keeps serving the stale cut and it looks like nothing changed.
- **Faces in video.** Seedance's input filter rejects photoreal human faces on Runware → route to **kie.ai** (`--backend kie`, the face path). Keep incidental heroes as silhouettes; use real faces only where intended.
- **Put a real person in the world.** Composite their photo into a scene with **GPT Image 2 edit** (keep likeness: "keep his EXACT face…"), then animate via kie.ai and wire it as a `vid:` chapter. (Flag to the user that this publishes their likeness.)
- **Deploy (Netlify).** Build a **pruned folder** — `index.html` + only the assets the page references — never the whole working dir. Create the site once (`netlify sites:create --name X --account-slug Y`), then `netlify deploy --prod --dir=<folder> --site <id>`. Verify the live URL + a couple of asset URLs return 200.
- **Never commit keys.** `.env` is gitignored; `.env.example` ships placeholders only; scripts read from `os.environ`. Audit before pushing.

## The loop in one line

**Refine → structure → generate scenes → split layers → build → animate → score → fix → re-score → ship.**

Re-skinning an existing world (palette + assets + copy + centerpiece) is hours, not days — that's the whole point of the engine. Build one, get three.
