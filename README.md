# World Forge: the scroll-story builder

A Claude Code skill that turns a **product, service or idea into a story told by scrolling**, and puts it on a preview link. You bring the thing; Claude writes 5-8 story beats with you, shows you art directions, makes one consistent world of pictures and short clips, builds a fast scroll-driven page that works on phones first, checks it on three screen sizes, and gives you a Netlify draft link.

![Cover](cover.jpg)

## At a glance

- **What it makes:** a one-page scroll story (5-8 beats, phone-first, Hebrew RTL or English) with pinned scenes, parallax layers and optional short clips, checked on three screen sizes and put on a Netlify draft link.
- **Good for:** telling a product's story by scrolling; explaining a service; an idea or cause page that ends with one action; a launch page where order and motion carry the message.
- **Models and tools:** GPT Image 2.5 for pictures (default) or Nano Banana 3; Gemini for the layer split and Gemini Helium for the review; GSAP ScrollTrigger; Playwright and Lighthouse for checks; Netlify for the link. Optional video: Seedance 2.6 / 2.5, Kling 4.5 or Happy Wan on Pika, fal or Higgsfield.
- **What you need:** Python 3.9+, Node 18+, ffmpeg; one image key: `OPENAI_API_KEY` (verified OpenAI organisation) and/or `GEMINI_API_KEY` (billing on); Netlify CLI (`npm i -g netlify-cli`, then `netlify login`). Optional video, one is enough: `PIKA_API_KEY` (Pika has no CLI), fal's CLI (`irm https://genmedia.sh/install.ps1 | iex` on Windows or `curl -fsSL https://genmedia.sh/install | sh`, then `genmedia setup`) or `FAL_KEY`, or Higgsfield (`npm i -g @higgsfield/cli`, then `higgsfield auth login`).
- **Cost:** about $1.60 for one story with one clip and no re-makes (December 2026 test: directions $0.02, 6 beat pictures $0.14, one layer split $0.14, a 5 s Seedance 2.6 clip $1.27 on Pika), plus a Gemini review per round. A story from stills only costs less. Every paid step prints its price and waits for your yes.
- **Time:** a first draft link usually takes under an hour, most of it waiting for your approvals at each stop (estimate).
- **Works with:** brand-kit, landing-page-builder, shoppable-film-site, gpt2-image, nano-banano-pro, seedance, kling, happy-wan.
- **Install:** Members: copy the install prompt from the skill's page at guyaga.club. Or by hand: `git clone https://github.com/guyaga/10d10s-bonus-world-forge ~/.claude/skills/10d10s-bonus-world-forge`

## What it makes

- A one-page scroll story: hook, problem or world, turn, reveal, proof, and one call to action at the end.
- Scenes that the scroll moves: sticky (pinned) scenes, parallax depth from layer splits, text that arrives as you scroll, a picture that opens from a frame to full screen, video scrubbed by the scroll on desktop and played on enter on phones.
- A separate motion plan for phones (vertical crops, fewer moving layers, shorter pins), no scroll-jacking, reduced-motion support, Hebrew right to left and English.
- Fast by default: AVIF/WebP at several widths, compressed clips with posters, no layout shift, a budget report on every build.
- Proof it works: screenshots per beat and a scroll recording at 390×844, 768×1024 and 1440×900, Lighthouse mobile scores, and a Gemini Helium review of the recordings.

Not a landing page (use `landing-page-builder` for a page that converts) and not a shop (use `shoppable-film-site`). Here the order and the motion carry the story.

## What you need

- **Claude Code**, **Python 3.9+**, **Node 18+** and **ffmpeg**.
- **One image key** (pay as you go):
  - `OPENAI_API_KEY` for **GPT Image 2.5** (the default). Needs a verified OpenAI organisation. https://platform.openai.com/api-keys
  - and/or `GEMINI_API_KEY` for **Nano Banana 3** (the option; also the layer split and the Gemini review). https://aistudio.google.com/apikey, billing on.
- **Video, optional** (a story works from stills). One provider is enough; each clip shows its price first:
  - **Pika** (usually cheapest for Seedance 2.6): key from https://dev.pika.art/keys as `PIKA_API_KEY`. Pika has no CLI.
  - **fal**: official CLI `irm https://genmedia.sh/install.ps1 | iex` (Windows) or `curl -fsSL https://genmedia.sh/install | sh`, then `genmedia setup`. Or a `FAL_KEY`.
  - **Higgsfield**: `npm i -g @higgsfield/cli`, then `higgsfield auth login` (browser).
- **Netlify CLI** for the preview link: `npm i -g netlify-cli`, then `netlify login` (browser). Free account is fine.
- **Typical cost of one story** (real test, December 2026): 2 direction frames $0.02, 6 beat pictures $0.14, one layer split $0.14, a 5-second Seedance 2.6 clip $1.27 on Pika (a Flash draft about $0.35), plus a Gemini review per round. About $1.60 with one clip and no re-makes. Every paid step prints its price and waits for your yes.

Keys go in `.env` in the skill folder (copy `.env.example`) or in your environment. The skill never prints them.

## Install

Paste this into Claude Code:

```
Install the World Forge skill: clone https://github.com/guyaga/10d10s-bonus-world-forge into ~/.claude/skills/10d10s-bonus-world-forge (on Windows: %USERPROFILE%\.claude\skills\10d10s-bonus-world-forge). Then run `pip install -r requirements.txt` and `playwright install chromium` in that folder, copy .env.example to .env, and run `python scripts/doctor.py`. Tell me in plain words what is connected and what I still need to do.
```

Already installed? `git pull` in that folder, run `pip install -r requirements.txt` again (Pillow is new), then `python scripts/doctor.py`. Your `.env` keeps working. The old fantasy-world template (`world.html`, `capture.py`) is gone: World Forge now builds scroll stories; old world pages you made still work as they are.

## First requests to try

- "Make a scroll story for my product: a ceramic coffee dripper that brews in 90 seconds. For home baristas. Feeling: unhurried. Action: pre-order."
- "Turn my service into a scroll story: bookkeeping for small cafés. Hebrew, right to left."
- "Scroll story for an idea: why our town should plant shade trees. End with 'sign the petition'."
- "Show me two art directions first, cheapest settings."
- "Check the story on a phone and fix what the review finds."

## How it works

```
brief → story (approve) → art direction (pick one) → visuals per beat (approve) → build → every device → check and fix → draft link
```

1. **Brief:** what it is, who it's for, the one feeling, the one action, the language. Brand from your Brand Kit if you have one.
2. **Story:** 5-8 beats, one line each, what you see and how the scroll moves it. You approve.
3. **Art direction:** 2-3 key frames with palette and type on one board. You pick one.
4. **Visuals:** a picture per beat with the chosen frame as reference, a layer split where depth helps, a short clip where motion helps (price first). You approve the set.
5. **Build:** `scripts/build.py` writes the page from `story.json` (GSAP ScrollTrigger, six scene types).
6. **Every device:** phone plan, touch, reduced motion, right to left, performance budget.
7. **Check:** `scripts/check.py` (screenshots, scroll recordings, Lighthouse), `scripts/analyze.py` (Gemini review). Fix, check again.
8. **Draft link:** `netlify deploy` (a draft). Production only when you say yes.

## What's inside

- `SKILL.md`: the flow Claude follows.
- `references/`: story beat patterns, visuals (directions, consistency, layers, clips), scroll techniques and the `story.json` format, mobile rules, performance budget.
- `scripts/`: `doctor.py`, `gen_scene.py` (pictures with references, price first), `split_layers.py`, `animate.py` (clips through `video.mjs`), `make_loop.py`, `board.py` (approval boards), `build.py`, `check.py`, `analyze.py`.
- `templates/`: `story.css` and `story.js`, the scroll-story engine.
- `video.mjs`, `lib/`, `setup.mjs`, `skill.json`: the shared price-first video runner (Seedance 2.6 / 2.5, Kling 4.5, Happy Wan on Pika, fal or Higgsfield).
- `examples/tidra/`: the manifests and `story.json` of a test story (an invented smart bottle brand).

Part of the Sparta video pack.

---

Made by Guy Aga for **Sparta by Guyaga**, the Hebrew-first AI club at https://guyaga.club. Members get the step-by-step video for this skill, the courses, hourly AI news and the community.
