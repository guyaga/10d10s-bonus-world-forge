# World Forge

A Claude Code skill that builds **immersive, cinematic, scroll-driven story-world websites**: you scroll and descend through a world, approach, fly through a threshold, meet one interactive centerpiece (an eye that opens, a portal, a relic that ignites), then the reveal and a hub of chapters. One reusable parallax engine, re-skinned per world, fed by AI-made art and video, then scored by an AI "jury" until it is good.

![Cover](cover.jpg)

## What it makes

- A self-contained parallax website (one HTML file + assets) with a 4-6 beat scroll journey, procedural embers/dust/fog, a cursor-tracked centerpiece, mobile nav, a brand-logo slot and click-to-play video chapters.
- Wide 16:9 master scenes, split into transparent parallax layers.
- Looping video backgrounds for the hero moments (a dragon breathing fire, a swirling portal).
- An optional Three.js "relief" scene and an optional 3D centerpiece from Meshy.
- A scored QA report: the live site is recorded as motion video and Gemini Helium grades it out of 100 with ranked fixes.

See `examples/emberwing.html` and `examples/emberwing-demo.mp4` (EMBERWING: a girl and her fire dragon).

## What you need

- **Claude Code**, **Python 3.9+**, **Node 18+** and **ffmpeg**.
- **One image key** (pay as you go):
  - `GEMINI_API_KEY` for **Nano Banana 3** (about $0.05 a 2K scene; also does the one-call layer split and the QA jury). https://aistudio.google.com/apikey, billing on.
  - and/or `OPENAI_API_KEY` for **GPT Image 2.5** (Sunburst for finals, Flare for cheap drafts). Needs a verified OpenAI organisation. Have ChatGPT + the Codex CLI? The `gpt2-image` skill can make the scenes through your plan instead.
- **Video, optional** (a world works from stills too). One provider is enough; every clip shows its price first:
  - **Pika** (usually cheapest for Seedance 2.6): API key from https://dev.pika.art/keys. Pika has no CLI.
  - **fal**: install the official CLI and log in: `irm https://genmedia.sh/install.ps1 | iex` (Windows) or `curl -fsSL https://genmedia.sh/install | sh`, then `genmedia setup`. Or a `FAL_KEY`.
  - **Higgsfield**: `npm i -g @higgsfield/cli`, then `higgsfield auth login` (browser). Uses your plan's credits.
- **Optional:** `MESHY_API_KEY` for a 3D centerpiece; the Netlify CLI (`npm i -g netlify-cli`, `netlify login`) to publish.
- **Typical cost of one world:** scenes and layers $0.50-1.50; a 5-second Seedance 2.6 Flash draft about $0.35 and a 720p final about $1.30 per clip on Pika; the QA jury a few cents.

Keys go in `.env` in the skill folder (copy `.env.example`) or in your environment. The skill never prints them.

## Install

Paste this into Claude Code:

```
Install the World Forge skill: clone https://github.com/guyaga/10d10s-bonus-world-forge into ~/.claude/skills/10d10s-bonus-world-forge (on Windows: %USERPROFILE%\.claude\skills\10d10s-bonus-world-forge). Then run `pip install -r requirements.txt` and `playwright install chromium` in that folder, copy .env.example to .env, and run `python scripts/doctor.py`. Tell me in plain words what is connected and what I still need to do.
```

Already installed? `git pull` in that folder, then run `python scripts/doctor.py`. Old `.env` keys keep working; `RUNWARE_API_KEY` and `KIE_API_KEY` are no longer used (video now goes through Pika, fal or Higgsfield).

## First requests to try

- "Forge a world: a deep-sea trench with a diver, the centerpiece is a giant bioluminescent eye."
- "Make a cheap draft of the scenes first, then the real ones when I like them."
- "Split the approach scene into parallax layers and show me them stacked."
- "Animate the reveal: the creature breathes, camera locked. Show me the price for a draft."
- "Record the site and score it with the jury, then fix the top three issues."

## How it works

```
refine (you) → structure → scenes → split layers → build → animate → score → fix → re-score → ship
```

1. **Refine:** four questions (world, hero, centerpiece, palette) before anything is spent.
2. **Structure:** a 4-6 beat journey (intro, approach, threshold, centerpiece, reveal, hub + CTA).
3. **Scenes:** `scripts/gen_scene.py` (GPT Image 2.5 or Nano Banana 3, `--draft` for a cheap look).
4. **Split:** `scripts/split_layers.py` (Nano Banana 3 one-call layer split, or keep/rebuild edits).
5. **Build:** copy `templates/world.html` (or `templates/scene3d.html` for one Three.js scene), wire the layers, set keyframes and copy.
6. **Animate:** `scripts/animate.py` → `video.mjs` (Seedance 2.6 / 2.6 Flash / 2.5, Happy Wan, Kling 4.5; price first) + `scripts/make_loop.py`.
7. **Score:** `scripts/capture.py` records the live site, `scripts/analyze.py` sends it to the Gemini Helium jury.

## Hard-won lessons (baked into the skill)

- Never lock scroll by toggling `overflow` on `html/body`: it kills `position:sticky`. Lock with JS `wheel`/`touchmove`.
- Don't hard-cut between acts. Fly through the threshold and go to black.
- Text never sits on a busy focal point. Put copy in negative space with a scrim.
- Locked-camera prompts loop best. Prefer a plain hard loop when the clip's start and end match.
- Silhouette heroes dodge the anatomy weakness and survive video models.
- A score plateau around 70+ usually means the rest is asset realism or real WebGL: a cost decision, not something to grind.

## What's inside

- `SKILL.md`: the instructions Claude follows.
- `scripts/`: `doctor.py` (setup check), `gen_scene.py`, `split_layers.py`, `gpt_image.py`, `nb3.py`, `animate.py`, `make_loop.py`, `capture.py`, `analyze.py`.
- `video.mjs`, `lib/`, `setup.mjs`, `skill.json`: the shared price-first video runner.
- `templates/`: `world.html` (the parallax engine) and `scene3d.html` (Three.js relief).
- `examples/`: the EMBERWING build, its scene and split manifests, and a demo video.

Part of the Sparta video pack.
