# 🔥 Bonus: World-Forge

> **10 Days 10 Skills — course bonus**
> Forge immersive, cinematic, scroll-driven **story-worlds** — a hero, a journey, and a signature interactive moment — from AI-generated assets. One reusable parallax engine, re-skinned per world.

![Cover](cover.jpg)

This is the skill behind worlds like **The Grove** (enchanted forest), **The Abyss** (deep sea), and **EMBERWING** (a girl and her fire dragon — built end-to-end in one session, including the dragon that breathes fire). You scroll and *descend through a world*: approach → fly through a threshold → a signature interactive centerpiece (an eye that opens, a portal, a relic that ignites) → the reveal → a hub of chapters.

It stitches together the tools from across the course:

| Step | Tool | Course day |
|---|---|---|
| Master scenes | **GPT Image 2** via Codex CLI | [Bonus: gpt2-image](https://github.com/guyaga/10d10s-bonus-gpt2-image) |
| Animate hero elements | **Seedance 2.0**, or **Kling via fal.ai** | [Day 5: Video](https://github.com/guyaga/10d10s-day04-video-generation) |
| 3D centerpiece (bonus) | **Meshy** image-to-3D | — |
| QA jury score | **Gemini 3.1 Pro** video analysis | [Day 2: Video Analyzer](https://github.com/guyaga/10d10s-day02-video-analyzer) |
| Build | A self-contained parallax engine (vanilla JS, GSAP-free) | [Day 10: Landing Pages](https://github.com/guyaga/10d10s-day10-landing-page) |

---

## ⭐ The one rule: refine BEFORE you generate

A world lives or dies on its **concept**, and asset generation is the expensive part. So the skill *always* starts by interviewing you — four decisions, with opinionated recommendations:

1. **The world** — volcanic caldera? deep trench? enchanted forest? ancient temple? cosmic void?
2. **The hero** — a tiny silhouette (a keeper, a rider, a diver) against immense scale.
3. **The signature centerpiece** — the one "wow": an eye that opens, a portal you fly through, an egg that hatches, a monolith that ignites.
4. **The palette & mood** — one disciplined palette, distinct from your other worlds.

### What actually gets great results

AI models are spectacular at **atmosphere, scale, and mood**, weak at fine anatomy up close. So the skill steers you toward what works:

- **Worlds:** volcanic/dragon, deep sea, foggy forests, ancient monuments, cosmic skies, frozen ranges — anything with **haze, depth, light, scale**.
- **Heroes:** a backlit **silhouette** (hides anatomy weakness, amplifies scale, and survives video gen — photoreal faces don't).
- **Centerpieces:** big, central, symmetrical, glowing — easy to layer-split and animate.
- **Motion for cheap:** drifting embers, fireflies, dust, fog, lava glow, bioluminescence as procedural layers.

---

## 🔁 The pipeline

```
refine (you) → structure → generate scenes → split layers → build → animate → score → fix → re-score → ship
```

1. **Refine** — `AskUserQuestion`, the four decisions above.
2. **Structure** — a 4–6 beat journey (intro · approach · threshold · centerpiece · reveal · hub+CTA).
3. **Generate** — `scripts/gen_scene.py` → wide 16:9 master scenes (GPT Image 2 via Codex), composed for depth.
4. **Split** — `scripts/split_layers.py` → foreground / focal / background planes (keep-one-element + magenta chroma-key).
5. **Build** — copy `templates/world.html`, wire the layers, set the keyframes + copy.
6. **Animate** — `scripts/animate.py` (Seedance → Kling-via-fal fallback) + `scripts/make_loop.py` for a seamless background loop. Optional: **Meshy** for a true-3D centerpiece.
7. **Score** — `scripts/capture.py` records the live site as real motion video → `scripts/analyze.py` sends it to a Gemini "awwwards jury" for a /100 score + ranked fixes. Fix the top issues, re-score.

---

## 🚀 Quick start

```bash
git clone https://github.com/guyaga/10d10s-bonus-world-forge
cd 10d10s-bonus-world-forge
cp .env.example .env          # fill in the keys you have
pip install -r requirements.txt
playwright install chromium   # for the QA capture

# 1) generate the scenes (edit examples/scenes.json first)
python scripts/gen_scene.py --manifest examples/scenes.json

# 2) split into parallax layers
python scripts/split_layers.py --manifest examples/splits.json

# 3) build: copy templates/world.html, point it at your assets, set copy + keyframes

# 4) animate the centerpiece / reveal
python scripts/animate.py --image assets/reveal_bg.png \
  --prompt "the dragon stays locked in place and breathes fire, embers swirl, camera static" \
  --duration 6 --out dragon_fire.mp4
python scripts/make_loop.py --in dragon_fire.mp4 --out assets/dragon_fire_loop.mp4 --mode crossfade

# 5) serve + score
python -m http.server 8000
python scripts/capture.py  --url http://localhost:8000/world.html --out motion.mp4 --frames 200
python scripts/analyze.py  --video motion.mp4 --brief "your world in one sentence"
```

---

## 🔑 Keys (set what you have — most steps degrade gracefully)

| Key | For | Required? |
|---|---|---|
| `OPENAI_API_KEY` | GPT Image 2 (via Codex CLI; needs a **verified** OpenAI org) | for scene generation |
| `GEMINI_API_KEY` | the QA jury score | for the QA loop |
| `RUNWARE_API_KEY` | **Seedance 2.0** video (preferred) | for animation |
| `FAL_KEY` | **Kling via fal.ai** video (fallback) | alt for animation |
| `KIE_API_KEY` | Seedance route that allows faces | optional |
| `MESHY_API_KEY` | **Meshy** image-to-3D centerpiece | bonus |

No video key? You still get a full parallax world from stills + procedural particles. No Gemini key? Skip the jury and eyeball it.

---

## 💡 Hard-won lessons (baked into the skill)

- **Never** lock scroll by toggling `overflow` on `html/body` — it kills `position:sticky`. Lock via JS `wheel`/`touchmove`.
- **Don't hard-cut between acts.** Fly *through* the threshold and go to **black** for spatial continuity (the jury punishes cross-fades).
- **Text never sits on a busy focal point.** Put copy in negative space with a scrim. (The #1 thing the jury flags.)
- **Locked-camera prompts loop best** — keep the subject still, animate only fire/embers/water/glow. Crossfade for directional motion, ping-pong for ambient.
- **Silhouette heroes** dodge the anatomy weakness and survive video gen.
- **Score plateaus (~70+)** usually mean the rest is generative-asset realism or true WebGL — that's a *cost decision* for the user, not something to grind on.

---

## ✨ v2 — the polish pass

The template now ships everything that made EMBERWING awwwards-grade:
- **Mobile hamburger nav** + full-screen overlay (desktop untouched)
- **Click-to-play video chapters** — a hub card opens a full-screen cinematic, and **previews its video on hover**
- **Brand-logo slot** on the intro (fades out on enter)
- Cursor-tracked **specular glint** on the centerpiece, cinematic grade, editorial type with a kinetic shimmer

See the **Polish playbook** in [`SKILL.md`](SKILL.md) for the video-loop rules (find one clean cycle, prefer a plain hard loop over a crossfade), the **kie.ai face route**, putting a real person in the world, and **Netlify deploy** steps.

🔥 **Live example:** EMBERWING is deployed at **https://emberwing-guyaga.netlify.app**

---

*Course bonus for 10 Days 10 Skills. Built by Guy Aga.*
