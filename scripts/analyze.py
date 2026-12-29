#!/usr/bin/env python3
"""
analyze.py - a Gemini Helium review of the scroll recordings that check.py made.
It watches the phone, tablet and laptop recordings and answers: does the scroll tell the story?

  python scripts/analyze.py --video check/scroll_phone.mp4 --video check/scroll_laptop.mp4 \
      --brief "Tidra smart bottle. Feeling: calm confidence. Action: join the first batch. Beats: hook, problem, turn, reveal, details, close"

Writes <first video folder>/review.md: a score out of 100 and the fixes ranked by impact. Fix the top 1-3, rebuild, check, review again.
Needs GEMINI_API_KEY and pip install google-genai. A review of three 15-second recordings used about 7k tokens in and 12k out
(most of it thinking) in December 2026; the token counts are printed after each review.
"""
import argparse, os, sys, time
from pathlib import Path
import _env  # noqa: F401  (loads .env)

REVIEW = """You review scroll-story websites (product, service or idea told by scrolling). You get screen recordings of ONE site
scrolled top to bottom, at these sizes: {screens}. Each recording is plain scrolling, like a visitor with a finger or a wheel.

THE BRIEF: {brief}

Be specific and honest, not flattering. Answer per point, naming the beat and the screen size:
1) Story: can you tell the beats apart and follow hook -> problem/world -> turn -> reveal -> proof -> action? Where does it get lost?
2) Does the scroll move the story (pinned scenes, depth, scrubbed video, text that arrives as you scroll), or is it a page with pictures?
3) Legibility: any text over a busy part of a picture, too small, low contrast, cut off, or covered on the phone?
4) Phone: does anything feel trapped (scroll that stops responding, pins that are too long), cropped badly, jumpy or slow?
5) Visual consistency: same world, product and palette in every beat? AI tells (warped product, odd hands, fake text)?
6) The end: is the one action obvious and easy to tap?

Then: SCORE: NN/100 on its own line, and TOP 5 FIXES ranked by impact, each one concrete (what to change, in which beat, at which size)."""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", action="append", required=True, help="a scroll recording (repeat for each screen size)")
    ap.add_argument("--brief", required=True)
    ap.add_argument("--model", default="gemini-helium")
    a = ap.parse_args()
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        sys.exit("pip install google-genai ; set GEMINI_API_KEY")
    if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")):
        sys.exit("GEMINI_API_KEY is not set. Make one at https://aistudio.google.com/apikey and put it in the skill's .env.")

    client = genai.Client()
    files = []
    for v in a.video:
        print(f"uploading {v} ...", flush=True)
        f = client.files.upload(file=v)
        while (info := client.files.get(name=f.name)).state.name == "PROCESSING":
            time.sleep(3)
        if info.state.name != "ACTIVE":
            sys.exit(f"upload failed for {v}")
        files.append(f)
    screens = ", ".join(Path(v).stem.replace("scroll_", "") for v in a.video)
    print("reviewing ...", flush=True)
    contents = []
    for v, f in zip(a.video, files):
        contents += [f"Recording: {Path(v).stem}", f]
    contents.append(REVIEW.format(brief=a.brief, screens=screens))
    r = client.models.generate_content(model=a.model, contents=contents,
                                       config=types.GenerateContentConfig(thinking_config=types.ThinkingConfig(thinking_level="high")))
    text = r.text or ""
    print("=" * 70); print(text); print("=" * 70)
    u = getattr(r, "usage_metadata", None)
    if u:
        print(f"tokens in {u.prompt_token_count}, out {(u.candidates_token_count or 0) + (u.thoughts_token_count or 0)}")
    out = Path(a.video[0]).with_name("review.md")
    out.write_text(text, encoding="utf-8")
    print("saved", out)
    for f in files:
        try:
            client.files.delete(name=f.name)
        except Exception:
            pass


if __name__ == "__main__":
    main()
