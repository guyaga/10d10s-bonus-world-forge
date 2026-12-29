#!/usr/bin/env python3
"""
split_layers.py - split a master scene into parallax layers.

Job types:
  layers  -> Nano Banana 3 splits the picture in ONE call: <out>_layer0.png (clean background) + one transparent
             PNG per named element, all at their exact original position. Best choice. Needs GEMINI_API_KEY.
  keep    -> keep one element, everything else becomes real transparency -> transparent PNG (GPT Image 2.5 or NB3)
  rebuild -> paint the background as if the foreground was never there    -> opaque PNG       (GPT Image 2.5 or NB3)

Split only where depth helps the story (usually 1-2 beats). Prints the price first; add --yes to spend.

Usage:
  python split_layers.py --manifest splits.json [--engine openai|nb3]   (--engine applies to keep/rebuild)
  python split_layers.py --manifest splits.json --yes

splits.json:
{
  "size": "2048x1152",
  "jobs": [
    {"image": "assets/approach.png", "type": "layers",
     "prompt": "Decompose this scene into 3 layers: (1) the clean background sky and caldera with the cliff and figure removed and filled in, (2) ONLY the glowing lair-mouth, (3) ONLY the dark foreground cliff with the small hooded figure.",
     "out": "assets/approach"},
    {"image": "assets/eye.png", "type": "keep",
     "prompt": "Keep ONLY the molten iris and pupil.", "out": "assets/eye_iris.png"}
  ]
}

Older manifests that ask for a magenta #ff00ff fill still work: that sentence is ignored.
"""
import argparse, json, re, sys
from concurrent.futures import ThreadPoolExecutor
from images import maker, estimator

KEEP_HINT = (" Keep it exactly where it is, at the same size, with the same light and detail."
             " Everything else is fully transparent: no background, no shadow, no halo.")

def clean(prompt):
    return re.sub(r"[^.]*(?:magenta|#ff00ff)[^.]*\.?", "", prompt, flags=re.I).strip()

def run(size, j, engine):
    t = j.get("type")
    if t == "layers":
        from nb3 import layers
        stem = re.sub(r"\.png$", "", j["out"], flags=re.I)
        return bool(layers(j["image"], clean(j.get("prompt", "Decompose the layers in this image.")), stem, size))
    if t == "keep":
        return maker(engine)(clean(j["prompt"]) + KEEP_HINT, j["out"], size, image=j["image"], transparent=True)
    if t == "rebuild":
        return maker(engine)(clean(j["prompt"]), j["out"], size, image=j["image"])
    print("skip unknown type", t)
    return False

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--engine", choices=["auto", "openai", "nb3"])
    ap.add_argument("--yes", action="store_true", help="really spend (only after the member approved the price)")
    a = ap.parse_args()
    with open(a.manifest, encoding="utf-8") as f:
        m = json.load(f)
    size = m.get("size", "2048x1152")
    total = 0.0
    for j in m["jobs"]:
        if j.get("type") == "layers":
            from nb3 import estimate
            c = estimate(size, "high", 1) + 0.08   # several images come back (a 2-layer split cost $0.14 in Dec 2026)
        else:
            c = estimator(a.engine)(size, "high", 1)
        total += c
        print(f"  {j.get('type'):8s} {j['image']}  about ${c:.2f}")
    print(f"About ${total:.2f} for {len(m['jobs'])} split job(s).")
    if not a.yes:
        print("Nothing was made. Show this price to the member; after a clear yes, run the same command with --yes.")
        return
    with ThreadPoolExecutor(3) as pool:
        done = list(pool.map(lambda j: run(m.get("size", "2048x1152"), j, a.engine), m["jobs"]))
    print(f"SPLIT DONE {sum(done)}/{len(done)}", flush=True)
    sys.exit(0 if all(done) else 1)

if __name__ == "__main__":
    main()
