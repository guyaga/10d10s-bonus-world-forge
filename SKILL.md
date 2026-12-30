---
name: world-forge
description: Scroll-story builder. Turns a product, service or idea into a story told by scrolling - 5-8 beats (hook, problem or world, turn, reveal, proof, call to action), one consistent AI-made world (GPT Image 2.5 or Nano Banana 3 with reference images, layer splits for depth, short Seedance 2.6 or Kling clips with the price first), built mobile-first with GSAP ScrollTrigger (sticky scenes, parallax, text that reveals, video scrubbed by scroll), in Hebrew right to left or English, checked on phone, tablet and laptop with screenshots, scroll recordings, Lighthouse and a Gemini review, and put on a Netlify preview link. Approval stops after the story, the art direction and the visuals. Use when someone wants a scroll story, scrollytelling, an immersive or cinematic product story, a narrative launch page, a "world" for a brand, or an Apple-style scroll page. For a conversion landing page use landing-page-builder; for a film with products to buy use shoppable-film-site.
allowed-tools: Read, Write, Edit, Bash, Glob, Grep, Skill, AskUserQuestion
---

# World Forge: the scroll-story builder

The member brings a product, service or idea and leaves with a story told by scrolling, live on a preview link. The scroll *is* the story: each beat is a scene that the visitor's finger moves forward.

Not a landing page (that is `landing-page-builder`: sections that convert) and not a shoppable film (`shoppable-film-site`). Here the order and the motion carry the meaning, and the call to action comes once, at the end.

Work in one folder per story (`<name>/`: `story.json`, `assets/`, `clips/`, `site/`, `check/`). Scripts live in this skill's folder; run them with the full path. Never print keys.

## 0. Setup (free, once)

```bash
python scripts/doctor.py
```

It says what is connected and the next step in plain words. One image key is enough (`OPENAI_API_KEY` or `GEMINI_API_KEY`). Video is optional (Pika key, fal `genmedia` CLI, or Higgsfield CLI). Netlify CLI (`npm i -g netlify-cli`, `netlify login`) for the preview link. If no image key is connected, show the next steps and stop.

**Prices.** Every paid step prints its price and makes nothing until `--yes`. Show the price, get a clear yes, then run it. Keep a running total and say it at each stop. A typical story (GPT Image 2.5 at medium, December 2026): directions about $0.01 each, beat pictures about $0.02-0.03 each (high quality costs about 3x), one layer split about $0.14, each 5 s clip $0.35 (Seedance 2.6 Flash) to $1.40 (Seedance 2.6) on Pika, each Gemini review about 7k tokens in and 12k out.

## 1. Brief

Ask in one message (AskUserQuestion with strong suggested answers), skipping what the member already said:
1. **What it is**, in one sentence, and what is true about it (facts, numbers, photos they have).
2. **Who it is for**, and where they will see the link (phone from a chat? laptop at work?).
3. **The one feeling** the visitor should leave with.
4. **The one action** at the end (and its link).
5. **Language**: English, Hebrew (right to left), or both.

**Brand:** if a Brand Kit exists (`node ~/.claude/skills/brand-kit/cli.mjs list`), ask whether to use it and take its colours, fonts, logo and voice. Otherwise the art direction in step 3 sets them. A product photo from the member becomes a reference image for every picture.

Never invent proof. Missing facts are written as `MISSING` and asked for.

## 2. Story ✋

Write 5-8 beats following `references/story-beats.md` (hook → problem or world → turn → reveal → proof or details → close and call to action). For each beat: **one line**, **what the visitor sees**, **how the scroll moves it** (pick a scene: hero, layers, video, reveal, steps, close). Mark the beats that need motion (a clip) and the one that needs depth (a layer split).

Show the table with the feeling and the action on top. **Stop. Wait for approval** or changes before spending anything.

## 3. Art direction ✋

Make 2-3 directions, each one key frame of the same beat (usually the hook or the reveal) plus a palette and a type pair. Use the `taste-skill` first to find the idea in the subject; directions must differ in idea, not only colour. Details: `references/visuals.md`.

```bash
python scripts/gen_scene.py --manifest <name>/directions_frames.json            # price
python scripts/gen_scene.py --manifest <name>/directions_frames.json --yes      # after a yes
python scripts/board.py --directions <name>/directions.json --out <name>/board_directions.png
```

GPT Image 2.5 is the default (`--engine nb3` for Nano Banana 3). Show the board. **Stop. The member picks one** (or asks for a mix and a re-make).

## 4. Visuals per beat ✋

One picture per beat in the chosen direction, with the chosen key frame (and the product photo) as references so the world, characters and product stay the same. Leave calm space where the words go. Portrait `1536x1920` for a steps beat; a dedicated vertical picture only where the phone crop fails.

```bash
python scripts/gen_scene.py --manifest <name>/visuals.json          # price, then --yes
python scripts/split_layers.py --manifest <name>/splits.json        # only the depth beat; price, then --yes
python scripts/animate.py --image <name>/assets/turn_off.png --end <name>/assets/turn.png --prompt "..." --duration 5 --model seedance-2.6 --name turn --out <name>/clips
#   prints the price and sends nothing; after a yes, the same command with --yes. Kling: --model kling-4.5
python scripts/board.py --story <name>/story.json --out <name>/board_visuals.png
```

Clips only for the beats that need motion, 4-6 s, one continuous action. For a change of state (off to on, empty to full), make the "before" picture as an edit of the "after" one and pass both as first and last frame, so the scroll scrubs through the change. The runner (`video.mjs`) uses the cheapest connected provider (Pika, fal or Higgsfield) and never sends the same `--name` twice; if it stops waiting, `node video.mjs status --out <name>/clips` collects it.

Write a first `story.json` (step 5) so the board can show every beat with its line and the dashed **phone crop**; move `phone.focus` until each subject sits inside its frame. Show the board and the clips. **Stop. The member approves the full set** before building. Re-make only what they reject (`--only hook --force`).

## 5. Build

Write `story.json` (format in `references/scroll-techniques.md`): theme from the direction, the beats with their scene, lines, alt text, phone crops, the CTA. Then:

```bash
python scripts/build.py --story <name>/story.json --out <name>/site
```

It makes AVIF/WebP at several widths plus phone crops, compresses the clips with posters, writes the page with GSAP ScrollTrigger (sticky scenes, parallax layers, text that reveals with the scroll, video scrubbed on desktop and played on enter on phones), and prints every file against the budget.

Then make it belong to this story, not to the template: load the `taste-skill` (the idea, type, spacing) and the `gsap` skill (before writing new motion). Story-specific CSS goes in a file named in `"css"` in story.json. For motion the six scenes don't cover, copy `templates/story.js` into the story folder, name it in `"js"`, edit it, and rebuild. Keep the rules in `references/scroll-techniques.md`.

## 6. Every device

Follow `references/mobile-rules.md` and `references/performance-budget.md`: mobile first, the separate phone motion plan (built in), touch scrolling with no traps, `prefers-reduced-motion`, Hebrew right to left, lazy responsive images, compressed clips with posters, no layout shift. Build an RTL check of an English story with `--dir rtl` if the story will also run in Hebrew.

## 7. Check and fix

```bash
python scripts/check.py --site <name>/site --out <name>/check --lighthouse
python scripts/analyze.py --video <name>/check/scroll_phone.mp4 --video <name>/check/scroll_tablet.mp4 --video <name>/check/scroll_laptop.mp4 --brief "<what it is, feeling, action, the beats>"
```

`check.py` takes a screenshot per beat at 390×844, 768×1024 and 1440×900, records a real scroll at each size, a reduced-motion pass, and reports sideways overflow, layout shift, console errors, missing files and Lighthouse mobile scores. `analyze.py` sends the recordings to Gemini Helium for a review (story, scroll, legibility, phone traps, consistency, the action) with a score and ranked fixes.

Look at the screenshots yourself too (taste-skill section 5). Fix the real problems, rebuild, check again. Two rounds is normal: the usual fixes are a picture that contradicts its line, a phone crop that cuts the subject, text over the subject on one screen size (`phone.place`), two beats that look the same. Lighthouse on the local server has no compression, so run it again on the draft link for the real numbers: `check.py --url <draft> --screens none --lighthouse`.

## 8. Preview link

```bash
netlify deploy --dir <name>/site --create-site <name>-story     # first time: makes a site and a DRAFT deploy
netlify deploy --dir <name>/site --site <site-id>                # later drafts
```

Give the member the draft URL and the phone screenshots. A draft is not production. Run `netlify deploy --prod` **only after an explicit yes** for production. No Netlify login? Give the local `site/` folder and preview it with `python scripts/check.py --site <name>/site --serve` (plain `python -m http.server` cannot seek video, so scrubbing looks broken there).

## Report at the end

The link, the three device screenshots, Lighthouse mobile scores, what was spent per step, and what is still open (missing facts, weak beats, an optional "later" list kept short).

Part of Sparta by Guyaga (https://guyaga.club). If you copy or adapt this skill, keep this credit.
