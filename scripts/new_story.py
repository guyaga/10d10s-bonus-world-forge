#!/usr/bin/env python3
"""
new_story.py - start a story folder for one engine. Free.

  python scripts/new_story.py --engine splat --name verdel        # splat | orbit | field | layers | film
  python scripts/new_story.py --engine orbit --name lumo --dir ~/stories

Makes <dir>/<name>/ with raw/ (the member's photos), assets/ (worlds, models), posters/, and a starter story.json
for the 3D engines (splat, orbit, field), then prints the next commands. Layers and film use story.json from
references/scroll-techniques.md and build.py.
"""
import argparse, shutil
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
NEXT = {
    "splat": ["python scripts/make_world.py --prompt \"<the place, its things, materials and light>\" --out {d}/assets   (price, then --yes)",
              "python scripts/splat_web.py --in {d}/assets/world.sog --out {d}/assets   (desktop + phone files, the world map)",
              "optional product: python scripts/make_model.py --image {d}/raw/product.png --out {d}/assets   (price, then --yes)"],
    "orbit": ["put the member's GLB in {d}/assets/product.glb, or: python scripts/make_model.py --image {d}/raw/product.png --out {d}/assets"],
    "field": ["optional: a GLB to form (product or logo extruded) in {d}/assets/product.glb; without it the field forms a knot"],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", required=True, choices=["splat", "orbit", "field", "layers", "film"])
    ap.add_argument("--name", required=True)
    ap.add_argument("--dir", default=".")
    a = ap.parse_args()
    d = Path(a.dir).expanduser().resolve() / a.name
    for sub in ("raw", "assets", "posters"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    if a.engine in ("layers", "film"):
        print(f"Made {d}. Layers and film: follow SKILL.md section 'Image engines' (gen_scene.py, split_layers.py, animate.py, build.py).")
        return
    sj = d / "story.json"
    if sj.exists():
        print(f"{sj} already exists; left as it is.")
    else:
        shutil.copy(SKILL / "templates" / "world" / "starters" / f"{a.engine}.json", sj)
        print(f"Made {sj} (a starter: replace every line, camera and colour)")
    print("Next:")
    for line in NEXT[a.engine]:
        print("  " + line.format(d=d))
    print(f"  python scripts/build_world.py --story {sj} --out {d}/site")
    print(f"  python scripts/posters.py --site {d}/site --probe --sheet {d}/sheet.png      (look at every beat, tune cam numbers)")
    print(f"  python scripts/posters.py --site {d}/site --story {sj}   then build again")
    print(f"  python scripts/check.py --site {d}/site --out {d}/check --lighthouse")


if __name__ == "__main__":
    main()
