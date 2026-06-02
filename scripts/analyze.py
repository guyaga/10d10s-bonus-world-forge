#!/usr/bin/env python3
"""
analyze.py — the "awwwards jury". Sends your captured motion video to Gemini for an
honest design critique + a /100 score + ranked fixes. Run it, fix the top 1-3, re-score.

Usage:
  python analyze.py --video motion.mp4 --brief "EMBERWING: a girl and her fire dragon, ember palette, the EYE is the interactive centerpiece, acts: ascent -> cave -> eye -> reveal -> hub"

Requires: pip install google-genai ; export GEMINI_API_KEY=...
"""
import argparse, sys, time

JURY = """You are a senior Awwwards / FWA jury member. This is a continuous-motion capture (real scroll, frame-by-frame) of an immersive scroll-driven parallax storytelling website.

THE BRIEF: {brief}

Critique HONESTLY and specifically (not flattering). Score these dimensions:
1) Hierarchy & typography (is copy legible over the art? integrated or slapped on?)
2) Composition / depth / parallax believability (real layered depth, or flat Ken-Burns scaling?)
3) Palette & cohesion across the acts (disciplined, or fatiguing / sloppy?)
4) The signature interactive centerpiece — does it read as alive and a satisfying moment, or a flat image?
5) Does it READ as an emotional world/story with a clear arc?
6) Flaws — legibility, seams from layer-splitting, generative AI-tells, transition cuts, pacing.

Then give an OVERALL DESIGN SCORE: NN/100 on its own line, and a TOP 5 RANKED, specific, actionable improvements (ordered by impact)."""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--brief", required=True)
    ap.add_argument("--model", default="gemini-3.1-pro-preview")
    a = ap.parse_args()
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        sys.exit("pip install google-genai ; set GEMINI_API_KEY")

    client = genai.Client()
    print("uploading...", flush=True)
    f = client.files.upload(file=a.video)
    while True:
        info = client.files.get(name=f.name)
        if info.state == "ACTIVE":
            break
        if info.state == "FAILED":
            sys.exit("upload FAILED")
        time.sleep(5)
    print("analyzing...", flush=True)
    r = client.models.generate_content(
        model=a.model,
        contents=[f, JURY.format(brief=a.brief)],
        config=types.GenerateContentConfig(
            thinking_config=types.ThinkingConfig(thinking_level="high")),
    )
    print("=" * 70); print(r.text); print("=" * 70)
    try:
        client.files.delete(name=f.name)
    except Exception:
        pass

if __name__ == "__main__":
    main()
