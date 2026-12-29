#!/usr/bin/env python3
"""
gen_scene.py - generate wide 16:9 master scenes, three at a time.

Engines: GPT Image 2.5 (OPENAI_API_KEY) or Nano Banana 3 (GEMINI_API_KEY). See images.py.

Usage:
  python gen_scene.py --manifest scenes.json                       # recommended
  python gen_scene.py --out approach.png --prompt "ACT 1 ..." [--style "..."] [--size 2048x1152]
  python gen_scene.py --manifest scenes.json --engine nb3          # Nano Banana 3
  python gen_scene.py --manifest scenes.json --draft               # cheap test: 1536x864, low quality (Flare on OpenAI)

scenes.json:
{
  "size": "2048x1152",
  "quality": "high",
  "out_dir": "assets",
  "style": "Cinematic concept-art master scene ... STRICT ember palette ... separable foreground/midground/background depth layers.",
  "scenes": [
    {"name": "approach.png", "prompt": "ACT 1 - THE ASCENT: a tiny hooded figure on a cliff ..."},
    {"name": "eye.png",      "prompt": "EXTREME CLOSE-UP of a colossal dragon EYE ..."}
  ]
}
"""
import argparse, json, os, sys
from concurrent.futures import ThreadPoolExecutor
from images import maker

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest")
    ap.add_argument("--out")
    ap.add_argument("--prompt")
    ap.add_argument("--style", default="")
    ap.add_argument("--size", default="2048x1152")
    ap.add_argument("--quality", default="high")
    ap.add_argument("--engine", choices=["auto", "openai", "nb3"])
    ap.add_argument("--draft", action="store_true", help="1536x864, low quality, Flare on OpenAI: for testing the flow cheaply")
    a = ap.parse_args()
    if a.draft:
        os.environ.setdefault("IMAGE_MODEL", "gpt-image-2.5-flare")
    make = maker(a.engine)

    if a.manifest:
        with open(a.manifest, encoding="utf-8") as f:
            m = json.load(f)
        out_dir, style = m.get("out_dir", "assets"), m.get("style", "")
        size, quality = m.get("size", a.size), m.get("quality", a.quality)
        if a.draft:
            size, quality = "1536x864", "low"
        with ThreadPoolExecutor(3) as pool:
            done = list(pool.map(lambda s: make((style + " " + s["prompt"]).strip(), os.path.join(out_dir, s["name"]), size, quality), m["scenes"]))
        print(f"DONE {sum(done)}/{len(done)} scenes", flush=True)
        sys.exit(0 if all(done) else 1)
    if not (a.out and a.prompt):
        sys.exit("Provide --manifest, or both --out and --prompt.")
    size, quality = ("1536x864", "low") if a.draft else (a.size, a.quality)
    sys.exit(0 if make((a.style + " " + a.prompt).strip(), a.out, size, quality) else 1)

if __name__ == "__main__":
    main()
