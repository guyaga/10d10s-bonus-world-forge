#!/usr/bin/env python3
"""
splat_web.py - make any Gaussian splat ready for the web: a desktop and a phone version, plus a map of the world. Free, local.

  python scripts/splat_web.py --in <story>/assets/world.sog --out <story>/assets
  python scripts/splat_web.py --in scan.ply --out <story>/assets --desktop 1200000 --phone 300000

Writes world_desktop.sog and world_phone.sog (adaptive decimation keeps detail where it matters, drops it in flat areas),
and prints where the floor, the ceiling and the open space are in the coordinates story.json uses (three.js: +Y up,
the camera looks down -Z). Files from fal Mundus and most phone captures have +Y pointing down: keep "flipY": true.
Needs Node 18+ (runs @playcanvas/splat-transform through npx) and numpy.
Budget: phone file under about 5 MB (300-400k splats), desktop under about 12 MB (0.8-1.2M splats).
"""
import argparse, shutil, subprocess, sys, tempfile
from pathlib import Path
import _env  # noqa: F401


def st(*args):
    npx = shutil.which("npx")
    if not npx:
        sys.exit("Node is needed (npx). Install Node 18+ from https://nodejs.org")
    r = subprocess.run([npx, "-y", "@playcanvas/splat-transform", "-q", "-w", *map(str, args)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", shell=sys.platform == "win32")
    if r.returncode != 0:
        sys.exit("splat-transform failed: " + (r.stderr or r.stdout)[-600:])


def read_ply(path):
    import numpy as np
    with open(path, "rb") as f:
        hdr = b""
        while True:
            line = f.readline()
            hdr += line
            if line.strip() == b"end_header":
                break
        h = hdr.decode()
        props = [l.split()[-1] for l in h.splitlines() if l.startswith("property")]
        n = int([l for l in h.splitlines() if l.startswith("element vertex")][0].split()[-1])
        d = np.frombuffer(f.read(n * 4 * len(props)), dtype="<f4").reshape(n, len(props))
    return d, props


def world_map(ply, flip):
    import numpy as np
    d, props = read_ply(ply)
    x, y, z = d[:, 0], d[:, 1], d[:, 2]
    if flip:
        y, z = -y, -z
    centre = (np.abs(x) < 0.4)
    print("\nWorld map (three.js coordinates, metres; the start camera is at 0,0,0 looking down -Z):")
    print(f"  extent x {x.min():.1f}..{x.max():.1f}   y {y.min():.1f}..{y.max():.1f}   z {z.min():.1f}..{z.max():.1f}")
    floor = np.percentile(y[centre & (z < -0.5) & (z > -4)], 25) if (centre & (z < -0.5) & (z > -4)).sum() > 50 else np.percentile(y, 5)
    print(f"  floor straight ahead at about y = {floor:.2f}  (a product standing on it: product.position y = {floor:.2f})")
    for zz in (-1, -2, -3, -4, -6, -8):
        s = (np.abs(x) < 0.5) & (z < zz + 0.5) & (z > zz - 0.5) & (y > floor + 0.3) & (y < floor + 2.0)
        print(f"  z {zz:>3}: {'open' if s.sum() < 40 else 'busy (' + str(int(s.sum())) + ' splats in the way)'} at eye level in the middle")
    print("  Look before you trust numbers: python scripts/posters.py --site <site> --probe --cam=0,0,0 --look=0,0,-3 --shot look.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--desktop", type=int, default=900000)
    ap.add_argument("--phone", type=int, default=350000)
    ap.add_argument("--no-flip", action="store_true", help="the file already has +Y up")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for tag, n in (("desktop", a.desktop), ("phone", a.phone)):
            ply = Path(tmp) / f"{tag}.ply"
            print(f"  {tag}: keeping about {n:,} splats ...", flush=True)
            st(a.src, "-N", "--decimate-adaptive", n, ply)
            st(ply, out / f"world_{tag}.sog")
            print(f"OK   {out / f'world_{tag}.sog'}  {(out / f'world_{tag}.sog').stat().st_size / 1e6:.1f} MB")
            if tag == "phone":
                try:
                    world_map(ply, not a.no_flip)
                except ImportError:
                    print("(pip install numpy for the world map)")


if __name__ == "__main__":
    main()
