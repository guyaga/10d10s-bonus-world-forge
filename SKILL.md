---
name: world-forge
description: Immersive scroll-story builder where the scroll is the camera. Turns a product, service or idea into an award-style (Awwwards / FWA level) one-page story told in 3D - fly through a Gaussian-splat world (made from a sentence, photos or a phone scan), turn a real 3D model of the product in the light, or watch a particle field form the idea - plus 2.5D depth layers and scroll-scrubbed AI video. Guides the member like a pro (opening questions, opinionated defaults, approval stops for story, visual direction, assets and build), uses their brand-kit brand.json and their own photos, clips, scans or GLB, works on phone, tablet and desktop with a poster-first load, reduced-motion stills and a loading budget, and checks itself with screenshots, scroll recordings and Lighthouse before a Netlify draft link. Use when someone wants a scroll story, scrollytelling, a 3D or immersive website, a Gaussian splat or 3DGS site, a product in 3D on scroll, an Apple-style scroll page, a cinematic launch story or a "world" for a brand. For a page that sells use landing-page-builder; for a film with products to buy use shoppable-film-site.
allowed-tools: Read, Write, Edit, Bash, Glob, Grep, Skill, AskUserQuestion
---

# World Forge: the scroll is the camera

The member brings a product, service or idea and leaves with a one-page story where scrolling moves a camera through a
world: each beat is a place the camera stops, the words are short, the action comes once at the end. You are the creative
director and the developer: ask what a pro asks, recommend with a reason, stop for approval at the four gates, and check
the work like a pro before you show it.

Not a landing page (`landing-page-builder`: sections that sell) and not a shoppable film (`shoppable-film-site`).

Scripts live in this skill's folder; run them with the full path. One folder per story (`<name>/`: `story.json`, `raw/`,
`assets/`, `posters/`, `site/`, `check/`). Never print keys. Every paid step prints its price first and runs only with `--yes`
after the member says yes; keep a running total and say it at each gate.

## The engines (details: references/world-engines.md)

| Engine | Feels like | Pick it when | Cost |
|---|---|---|---|
| **Splat Flight** | walking through a real place | the thing lives in a place (workshop, greenhouse, studio, venue, shop) | $0.50 AI world, or free phone scan; +$0.30 product model |
| **Product Orbit** | holding the product in the light | an object you could hold | $0.30 model (or their own GLB) |
| **Particle Field** | an idea forming out of nothing | nothing physical to show: software, a method, a cause | free |
| **Depth Layers** (2.5D) | stepping into a painting | strong pictures or an illustrated world; lightest page | ~$0.30 |
| **Scrubbed Film** | directing a film with your thumb | a change of state or a process | $0.35-1.40 per clip |

All five: phone-first, poster or still fallback for reduced motion and old devices, a loading budget printed on every build.

## 0. Setup (free, once)

```bash
python scripts/doctor.py
```

It says what is connected and the next step in plain words. Nothing is required for the Particle Field. A fal key (`FAL_KEY`)
makes AI splat worlds and product models; an image key (`OPENAI_API_KEY` or `GEMINI_API_KEY`) makes pictures for the image
engines and a product photo when the member has none. Netlify CLI (`npm i -g netlify-cli`, `netlify login`) for the draft link.

## 1. Guided opening (what a pro asks first)

Ask in one message (AskUserQuestion, strong suggested answers), skip what is already known:

1. **What is it, in one sentence, and what is true about it?** Numbers, materials, a result. *Why: the story is built from facts; nothing gets invented.*
2. **Where does it live?** A place (workshop, shop, nature, a room), an object on a table, or nowhere physical. *Why: this picks the engine.*
3. **Who sees the link, and on what?** Phone from a chat, laptop at work. *Default: phone first, because most links open from a chat.*
4. **The one feeling** the visitor leaves with. *Default: calm confidence, because quiet stories feel premium.*
5. **The one action** and its link. *Why: one action converts better than three.*
6. **What do you already have?** Brand kit, product photos, a GLB/CAD file, a phone scan, clips. *Why: their own material beats generated material.*
7. **Language:** English, Hebrew (right to left), or both.

**Brand:** if a Brand Kit exists (`node ~/.claude/skills/brand-kit/cli.mjs list`), ask whether to use it; `build_world.py --brand
<brand.json>` takes its colours and fonts. Otherwise the visual direction (step 3) sets them.

**Recommend an engine now**, in one line with the reason, e.g. "Splat Flight: your planters are made in a greenhouse, so the
reader walks through it and finds the product on the floor." Offer one alternative.

## 2. Gate 1: the story ✋

Write 5-7 beats (`references/story-beats.md`): hook, world or problem, turn, reveal, details or proof, close. For each beat:
**one line** (4-12 words), **what the camera sees**, **how the camera moves** (closer, up, around, pull back) and why.
Put the feeling and the action above the table. Missing proof is written `MISSING` and asked for.

**Stop. Wait for approval** before spending anything.

## 3. Gate 2: visual direction ✋

Show the look before making the full set (use the `taste-skill` to find the idea in the subject, not a template):
- **Splat:** a $0.06 draft world (`make_world.py --route fast`) gives a 360 panorama of the place; show it with the palette and the
  type pair. Or the member's own scan. Re-prompt until the place is right (light, materials, time of day).
- **Orbit:** the product photo (theirs, or one made with `gpt2-image` / `nano-banano-pro`: whole product, plain light background,
  three-quarter view) next to two stage moods (colours, light angle).
- **Field:** two palettes and the shape sequence.
- **Layers / film:** 2-3 key frames on a board (`gen_scene.py`, `board.py`, see "Image engines" below).

Opinionated defaults: a serif display face with character plus a quiet grotesk (default Instrument Serif + Geist), one accent
colour taken from the world, dark backgrounds for 3D (the world glows), mono labels for the small text.

**Stop. The member picks one** (or asks for a mix).

## 4. Gate 3: the asset set ✋

```bash
python scripts/new_story.py --engine splat --name <name>                                  # folder + starter story.json
python scripts/make_world.py --prompt "<place, things, materials, light>" --out <name>/assets   # price; then --yes
python scripts/make_world.py --photo a.jpg --photo b.jpg --prompt "..." --out <name>/assets       # from their photos
python scripts/splat_web.py --in <name>/assets/world.sog --out <name>/assets               # desktop + phone files, world map
python scripts/make_model.py --image <name>/raw/product.png --out <name>/assets --name product   # price; then --yes
```

- Their own splat (`.ply/.spz/.sog` from Scaniverse, Polycam, Marble, Postshot): put it in `assets/` and run `splat_web.py`.
- Their own GLB: put it in `assets/product.glb` (shrink big files: `npx -y @gltf-transform/cli optimize in.glb out.glb --compress meshopt --texture-compress webp`).
- A stopped wait: the same command with `--resume` collects it; nothing is sent twice (`assets/fal_jobs.json`).

Then write `story.json` (format in `references/world-engines.md`), build once, and **find the cameras by looking**:

```bash
python scripts/build_world.py --story <name>/story.json --out <name>/site
python scripts/posters.py --site <name>/site --probe --cam=0,0,1 --look=0,-0.2,-4 --shot <name>/look.png   # one view
python scripts/posters.py --site <name>/site --probe --sheet <name>/sheet.png                              # every beat
```

Follow "Finding good cameras" in `references/world-engines.md` (floor height from `splat_web.py`, never through a wall or
plant, closer and narrower for the reveal, pull back for the close, product standing on something with its shadow).
Show the contact sheet, the world panorama or scan, and the model. **Stop. The member approves the set.**

## 5. Gate 4: build and check ✋

```bash
python scripts/posters.py --site <name>/site --story <name>/story.json          # stills: first paint, reduced motion, no-WebGL
python scripts/build_world.py --story <name>/story.json --out <name>/site [--brand <brand.json>]
python scripts/check.py --site <name>/site --out <name>/check --lighthouse      # 3 screens, recordings, reduced motion, Lighthouse
python scripts/analyze.py --video <name>/check/scroll_phone.mp4 --video <name>/check/scroll_laptop.mp4 --brief "<what, feeling, action, beats>"   # optional Gemini review
```

The build prints the loading budget (first view under 450 KB, phone 3D under 7 MB, desktop under 16 MB). `check.py` takes a
screenshot per beat at 390x844, 768x1024 and 1440x900, records a real scroll at each, tests reduced motion, and reports console
errors, missing files, sideways scroll, layout shift and the time until the 3D is ready.

Make it belong to this story, not to the template: story CSS in a file named in `"css"`; for motion the runtime does not cover,
copy `templates/world/world.js` next to the story, edit it, and name it in the build (load the `gsap` skill first).

**Run `references/pro-checklist.md` line by line** with the screenshots and recordings open. Fix, rebuild, check again (two
rounds is normal: a camera through a plant, words over the subject on one screen, an accent colour that disappears on one beat).
Only then show the member: phone screenshots first, then the recordings. **Stop. The member approves the build.**

## 6. Draft link

```bash
netlify deploy --dir <name>/site --create-site <name>-story     # first time: a site and a DRAFT deploy
netlify deploy --dir <name>/site --site <site-id>                # later drafts
python scripts/check.py --url <draft-url> --out <name>/check-live --screens none --lighthouse   # real (compressed) numbers
```

A draft is not production. `netlify deploy --prod` **only after an explicit yes**. No Netlify login? Give the `site/` folder and
preview it with `python scripts/check.py --site <name>/site --serve`.

## Image engines (Depth Layers, Scrubbed Film)

The original World Forge pipeline, for stories that start from pictures or footage. Details: `references/visuals.md`,
`references/scroll-techniques.md`, `references/mobile-rules.md`, `references/performance-budget.md`.

```bash
python scripts/gen_scene.py --manifest <name>/directions_frames.json          # direction frames: price, then --yes
python scripts/board.py --directions <name>/directions.json --out <name>/board_directions.png
python scripts/gen_scene.py --manifest <name>/visuals.json                    # a picture per beat, chosen frame as reference
python scripts/split_layers.py --manifest <name>/splits.json                  # depth layers for one beat
python scripts/animate.py --image <name>/assets/turn_off.png --end <name>/assets/turn.png --prompt "..." --duration 5 --model seedance-2.6 --name turn --out <name>/clips
python scripts/build.py --story <name>/story.json --out <name>/site            # six scene types, GSAP ScrollTrigger
```

GPT Image 2.5 is the default picture model (`--engine nb3` for Nano Banana 3). Clips run through `video.mjs` on the cheapest
connected provider (Pika, fal or Higgsfield) and are scrubbed by the scroll on desktop, played on enter on phones. The
member's own clips go in `clips/` and photos in `raw/` the same way.

## Prices (December 2026, fal and OpenAI list prices)

| Step | Price |
|---|---|
| Splat world draft (Mundus fast, panorama + front view) | $0.06 |
| Splat world (Mundus dev, 8 camera moves, about 1.8M splats) | $0.50 |
| Product model (Trellis 2, GLB 30k vertices) / (Hunyuan3D v3 with PBR) | $0.30 / $0.90 |
| Product photo (GPT Image 2.5, 1024px medium) | about $0.02 |
| Picture per beat (image engines) / layer split / 5 s clip | $0.02-0.03 / $0.14 / $0.35-1.40 |
| Posters, build, checks, Lighthouse | free |

A typical Splat Flight story with a product: about $0.85 with no re-makes (the showcase cost $0.81); budget $2 with retries.

## Report at the end

The draft link, phone, tablet and laptop screenshots, the scroll recording, Lighthouse scores (draft), what was spent per step,
and what is still open (missing facts, weak beats, an "optional later" list kept short).

Part of Sparta by Guyaga (https://guyaga.club). If you copy or adapt this skill, keep this credit.
