#!/usr/bin/env python3
"""
make_world.py - a Gaussian-splat world (a real 3D place made of millions of soft points) for the Splat Flight engine.
Prints the price and sends nothing until --yes.

  python scripts/make_world.py --prompt "an old glass greenhouse at golden morning light, ..." --out <story>/assets --name world
  python scripts/make_world.py --photo a.jpg --photo b.jpg --prompt "..." --out <story>/assets --name world --yes
  python scripts/make_world.py --pano pano.png --prompt "what the panorama shows" --out ... --yes
  python scripts/make_world.py --out <story>/assets --name world --resume        # collect a stopped wait, never resent

Routes (fal, FAL_KEY):
  dev    speridlabs/mundus-dev        $0.50  default: walks up to 8 camera moves to fill what the start cannot see
  fast   speridlabs/mundus-dev/fast   $0.06  draft: only what the starting camera sees (fine for a straight push-in)
  pro    speridlabs/mundus-pro        price shown by fal; up to 10 photos, bigger worlds
Output: <name>.sog (compressed splats for the web, Spark loads it) plus the panorama it built from.
The world's axes: metres, +X right, +Y down, +Z ahead, the camera starts at the origin.

Other ways to get a splat (no script needed, then put the .ply/.spz/.sog in assets/):
  - Phone capture: Scaniverse (free, on-device, exports PLY/SPZ), Polycam (Gaussian splat export), Luma's app.
    Walk slowly around/through the place for 1-2 minutes, steady light, no people moving.
  - World Labs Marble (marble.worldlabs.ai, or its API: credits from $5, a world about $1.30, SPZ export on paid plans).
  - Desktop training from a video: Postshot, or Brush (free, open source).
  Shrink any splat for the web: npx -y @playcanvas/splat-transform in.ply out.sog
"""
import argparse, json, sys
from pathlib import Path
import _env  # noqa: F401
import fal_queue as fq

ROUTES = {"dev": ("speridlabs/mundus-dev", 0.50), "fast": ("speridlabs/mundus-dev/fast", 0.06), "pro": ("speridlabs/mundus-pro", None)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", default="")
    ap.add_argument("--photo", action="append", default=[], help="up to 4 photos of one place (the first = straight ahead)")
    ap.add_argument("--pano", help="a 2:1 equirectangular panorama, 2048-8192 px wide")
    ap.add_argument("--out", required=True)
    ap.add_argument("--name", default="world")
    ap.add_argument("--route", choices=ROUTES, default="dev")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    endpoint, price = ROUTES[a.route]
    out = Path(a.out)
    if not (a.yes or a.resume):
        if not (a.prompt or a.photo or a.pano):
            sys.exit("Give --prompt, --photo or --pano.")
        p = f"about ${price:.2f}" if price else "see https://fal.ai/models/" + endpoint
        print(f"PRICE  1 splat world with {endpoint}: {p} (fal list price, Dec 2026). Nothing sent.")
        print("       Run the same command with --yes after the member says yes.")
        return
    if a.resume:
        job = json.loads((out / "fal_jobs.json").read_text())[f"world-{a.name}"]
    else:
        payload = {"prompt": a.prompt, "output_format": "sog"}
        if a.photo:
            payload["image_urls"] = [fq.upload(x) for x in a.photo[:4]]
        if a.pano:
            payload["panorama_image_url"] = fq.upload(a.pano)
        if a.seed is not None:
            payload["seed"] = a.seed
        if a.route == "dev":
            payload["max_camera_moves"] = 8
        job = fq.submit(endpoint, payload, out, f"world-{a.name}")
    res = fq.wait(job, minutes=30)
    (out / f"{a.name}_result.json").write_text(json.dumps(res, indent=2))
    got = []
    for path, url, fname in fq.find_urls(res):
        low = (fname or url).lower()
        if path.startswith("world") and (low.endswith(".sog") or low.endswith(".ply") or "sog" in path):
            got.append(fq.download(url, out / f"{a.name}{'.sog' if '.sog' in low or 'sog' in path else '.ply'}"))
        elif path.startswith("panorama"):
            got.append(fq.download(url, out / f"{a.name}_pano{Path(low.split('?')[0]).suffix or '.png'}"))
    for g in got:
        print(f"OK   {g}  ({g.stat().st_size // 1024} KB)")
    print(f"     {res.get('num_gaussians', '?')} splats.  Spent about ${price or 0:.2f}.")


if __name__ == "__main__":
    main()
