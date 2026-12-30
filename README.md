# World Forge: the scroll is the camera

A Claude Code skill that turns a **product, service or idea into an immersive scroll story**: scrolling moves a camera through a world. Walk through a Gaussian-splat place made from one sentence, a few photos or a phone scan; turn a real 3D model of the product in the light; watch a particle field form an idea. Claude guides you like a creative director (the questions a pro asks, a recommendation with a reason, four approval stops), builds a fast page that works on phone, tablet and desktop, checks it on all three, and gives you a Netlify draft link.

![Cover](cover.jpg)

## At a glance

- **What it makes:** a one-page 3D scroll story (5-7 beats) in one of five engines: **Splat Flight** (fly through a Gaussian-splat world), **Product Orbit** (a real GLB of the product), **Particle Field** (an idea forming, free), **Depth Layers** (2.5D from pictures) or **Scrubbed Film** (AI video scrubbed by the scroll). English or Hebrew (right to left).
- **Good for:** a product with a place (made in a workshop, sold in a shop), an object people should want to hold, a service or an idea with nothing to photograph, a launch where the order and the motion carry the message.
- **How it guides you:** opening questions with defaults and reasons, then four stops: story beats, visual direction, the asset set, the build. A pro checklist runs before you see anything. Your Brand Kit (`brand.json`), photos, scans, GLB files and clips are used first.
- **Models and tools:** three.js r180, Spark 2.5 (splats), GSAP 3.15 ScrollTrigger, Lenis; fal Mundus (AI splat worlds), Trellis 2 or Hunyuan3D v3 (product models); GPT Image 2.5 or Nano Banana 3 (pictures); Seedance 2.6 / Kling 4.5 (clips, optional); splat-transform and gltf-transform; Playwright and Lighthouse for checks; Netlify for the link.
- **What you need:** Python 3.9+, Node 18+, ffmpeg. For AI worlds and models a fal key (`FAL_KEY`). For pictures `OPENAI_API_KEY` or `GEMINI_API_KEY`. Netlify CLI for the link. The Particle Field, a phone scan or your own GLB need no key.
- **Cost:** a Splat Flight story with a product about $0.85 (December 2026 showcase: world $0.50, product model $0.30, product photo $0.01). Particle Field: free. Every paid step prints its price and waits for your yes.
- **Works on:** phones and tablets get a lighter world and a lifted frame; reduced motion and old devices get still posters; the first paint is a poster, the 3D loads after.
- **Works with:** brand-kit, taste-skill, gsap, gpt2-image, nano-banano-pro, seedance, kling, landing-page-builder, shoppable-film-site.
- **Install:** Members: copy the install prompt from the skill's page at guyaga.club. Or by hand: `git clone https://github.com/guyaga/10d10s-bonus-world-forge ~/.claude/skills/10d10s-bonus-world-forge`

## What you need

- **Claude Code**, **Python 3.9+**, **Node 18+** (the 3D tools run through `npx`) and **ffmpeg**.
- **fal** for AI splat worlds ($0.50, draft $0.06) and product models ($0.30): make a key at https://fal.ai/dashboard/keys and put `FAL_KEY=...` in `.env`. The fal CLI also works: `irm https://genmedia.sh/install.ps1 | iex` (Windows) or `curl -fsSL https://genmedia.sh/install | sh`, then `genmedia setup`.
- **Free routes, no key:** a splat from your phone (Scaniverse is free and exports PLY/SPZ; Polycam exports splats too), a GLB from your CAD tool or Meshy, the Particle Field.
- **Pictures** (image engines, or a product photo when you have none): `OPENAI_API_KEY` for GPT Image 2.5 (verified organisation) or `GEMINI_API_KEY` for Nano Banana 3.
- **Video, optional** (Scrubbed Film): Pika key (`PIKA_API_KEY`, no CLI), fal, or Higgsfield (`npm i -g @higgsfield/cli`, `higgsfield auth login`).
- **Netlify CLI** for the draft link: `npm i -g netlify-cli`, then `netlify login` (a browser opens). Free account is fine.

Keys go in `.env` in the skill folder (copy `.env.example`) or in your environment. The skill never prints them.

## Install

Paste this into Claude Code:

```
Install the World Forge skill: clone https://github.com/guyaga/10d10s-bonus-world-forge into ~/.claude/skills/10d10s-bonus-world-forge (on Windows: %USERPROFILE%\.claude\skills\10d10s-bonus-world-forge). Then run `pip install -r requirements.txt` and `playwright install chromium` in that folder, copy .env.example to .env, and run `python scripts/doctor.py`. Tell me in plain words what is connected and what I still need to do.
```

Already installed? `git pull` in that folder, run `pip install -r requirements.txt` again (numpy is new), then `python scripts/doctor.py`. Your `.env` keeps working, and the picture-and-clip pipeline (`build.py`, `story.json` with scenes) works as before: it is now the Depth Layers and Scrubbed Film engines.

## First requests to try

- "Make a 3D scroll story for my product: a stoneware planter with a 21-day water reservoir, made in a greenhouse. Phone first. Action: reserve."
- "I have a phone scan of my coffee shop (shop.ply). Fly the visitor from the door to the counter and end on 'book a table'."
- "Product Orbit for my headphones, here is the GLB. Dark studio, warm light."
- "A particle story for my app idea: scattered notes become one plan. Free, no keys."
- "Show me the free field demo first." (`examples/field-demo`)

## How it works

```
questions → story (approve) → visual direction (approve) → assets (approve) → build + pro checklist (approve) → draft link
```

1. **Guided opening:** what it is and what is true, where it lives, who opens the link on what, the feeling, the action, what you already have. Claude recommends an engine in one line.
2. **Story:** 5-7 beats, one line each, what the camera sees and how it moves. You approve.
3. **Visual direction:** a $0.06 draft world (a 360 panorama of the place) or your scan, the product photo and stage moods, palettes and type. You pick.
4. **Assets:** the full splat world, a desktop and a phone version with a map of the floor and open space, the product model, a contact sheet of every camera. You approve.
5. **Build and check:** posters (first paint, reduced motion), the page, three screen sizes with screenshots and scroll recordings, Lighthouse, then a pro checklist. You approve.
6. **Draft link:** `netlify deploy` (a draft). Production only when you say yes.

## What's inside

- `SKILL.md`: the guided flow Claude follows.
- `references/`: `world-engines.md` (the five engines, story.json, finding cameras), `pro-checklist.md`, `story-beats.md`, `visuals.md`, `scroll-techniques.md`, `mobile-rules.md`, `performance-budget.md`.
- `scripts/` (3D): `new_story.py`, `make_world.py` (splat worlds), `make_model.py` (GLB), `splat_web.py` (web versions and world map), `build_world.py`, `posters.py` (stills and camera probes), `check.py` (three screens, recordings, Lighthouse), `fal_queue.py`.
- `scripts/` (image engines): `gen_scene.py`, `split_layers.py`, `animate.py`, `make_loop.py`, `board.py`, `build.py`, `analyze.py`, `doctor.py`.
- `templates/world/`: the 3D runtime (`world.js`, `world.css`) and starter story files; `templates/story.*`: the 2.5D/film runtime.
- `video.mjs`, `lib/`, `setup.mjs`, `skill.json`: the shared price-first video runner.
- `examples/verdel/`: the showcase story (an invented planter, Splat Flight + product model); `examples/field-demo/`: a free Particle Field story; `examples/tidra/`: an image-engine story.

Part of the Sparta video pack.

---

Made by Guy Aga for **Sparta by Guyaga**, the Hebrew-first AI club at https://guyaga.club. Members get the step-by-step video for this skill, the courses, hourly AI news and the community.
