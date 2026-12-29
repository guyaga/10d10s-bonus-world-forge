#!/usr/bin/env python3
"""
gen_scene.py - make the pictures of a scroll story: direction key frames (step 3) and beat visuals (step 4).

Engines: GPT Image 2.5 (OPENAI_API_KEY, default) or Nano Banana 3 (GEMINI_API_KEY). See images.py.
It ALWAYS prints the price first and makes nothing until you add --yes.
Files that already exist are skipped (so a re-run only makes what is missing); --force re-makes them.

Usage:
  python gen_scene.py --manifest visuals.json                 # price only
  python gen_scene.py --manifest visuals.json --yes           # make them
  python gen_scene.py --manifest visuals.json --only hook,reveal --force --yes   # re-make two
  python gen_scene.py --manifest visuals.json --draft --yes   # cheap look: low quality, Flare on OpenAI

Manifest (see examples/tidra/visuals.json):
{
  "out_dir": "assets", "size": "2048x1152", "quality": "medium",
  "style": "shared art direction: palette, light, lens, materials ... no text, no logos",
  "refs": ["assets/direction_b.png", "brand/product.png"],     # sent with EVERY picture: keeps the world consistent
  "scenes": [
    {"name": "hook.png", "prompt": "..."},
    {"name": "details.png", "prompt": "...", "size": "1536x1920", "refs": ["assets/hook.png"]}   # extra refs add to the shared ones
  ]
}
"""
import argparse, json, os, sys
from concurrent.futures import ThreadPoolExecutor
from images import maker, estimator, engine

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest")
    ap.add_argument("--out")
    ap.add_argument("--prompt")
    ap.add_argument("--ref", action="append", default=[], help="reference image (repeatable)")
    ap.add_argument("--style", default="")
    ap.add_argument("--size", default="2048x1152")
    ap.add_argument("--quality", default="medium")
    ap.add_argument("--engine", choices=["auto", "openai", "nb3"])
    ap.add_argument("--only", help="comma list of scene names (without .png) to make")
    ap.add_argument("--force", action="store_true", help="re-make files that already exist")
    ap.add_argument("--draft", action="store_true", help="low quality (Flare on OpenAI): for testing the flow cheaply")
    ap.add_argument("--yes", action="store_true", help="really spend (only after the member approved the price)")
    a = ap.parse_args()
    if a.draft:
        os.environ.setdefault("IMAGE_MODEL", "gpt-image-2.5-flare")
    eng = engine(a.engine)

    if a.manifest:
        with open(a.manifest, encoding="utf-8") as f:
            m = json.load(f)
        out_dir, style = m.get("out_dir", "assets"), m.get("style", "")
        base_refs = m.get("refs", [])
        jobs = []
        for s in m["scenes"]:
            stem = os.path.splitext(s["name"])[0]
            if a.only and stem not in a.only.split(","):
                continue
            out = os.path.join(out_dir, s["name"])
            if os.path.exists(out) and not a.force:
                print(f"have {out}")
                continue
            q = "low" if a.draft else s.get("quality", m.get("quality", a.quality))
            jobs.append(dict(prompt=(style + " " + s["prompt"]).strip(), out=out, size=s.get("size", m.get("size", a.size)),
                             quality=q, refs=base_refs + s.get("refs", [])))
    else:
        if not (a.out and a.prompt):
            sys.exit("Provide --manifest, or both --out and --prompt.")
        jobs = [dict(prompt=(a.style + " " + a.prompt).strip(), out=a.out, size=a.size,
                     quality="low" if a.draft else a.quality, refs=a.ref)]

    missing = [r for j in jobs for r in j["refs"] if not os.path.exists(r)]
    if missing:
        sys.exit("Reference images not found: " + ", ".join(sorted(set(missing))))
    if not jobs:
        print("Nothing to make (all files exist; use --force to re-make).")
        return
    est = estimator(a.engine)
    total = 0.0
    print(f"Engine: {'GPT Image 2.5 (' + os.environ.get('IMAGE_MODEL', 'gpt-image-2.5-sunburst') + ')' if eng == 'openai' else 'Nano Banana 3'}")
    for j in jobs:
        c = est(j["size"], j["quality"], len(j["refs"]))
        total += c
        print(f"  {os.path.basename(j['out']):28s} {j['size']:>10s} {j['quality']:6s} refs {len(j['refs'])}  about ${c:.2f}")
    print(f"About ${total:.2f} for {len(jobs)} picture(s). The real cost is printed after each one.")
    if not a.yes:
        print("Nothing was made. Show this price to the member; after a clear yes, run the same command with --yes.")
        return
    make = maker(a.engine)
    with ThreadPoolExecutor(3) as pool:
        done = list(pool.map(lambda j: make(j["prompt"], j["out"], j["size"], j["quality"], image=j["refs"] or None), jobs))
    print(f"DONE {sum(done)}/{len(done)} pictures", flush=True)
    sys.exit(0 if all(done) else 1)

if __name__ == "__main__":
    main()
