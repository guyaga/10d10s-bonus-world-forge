#!/usr/bin/env python3
"""
posters.py - render one still per beat from the real 3D scene. Free and local.
The posters are the first paint (fast LCP), the reduced-motion version and the fallback when WebGL2 is missing.

  python scripts/posters.py --site <name>/site --story <name>/story.json          # -> <name>/posters/NN-desk.webp, NN-phone.webp
  python scripts/build_world.py --story <name>/story.json --out <name>/site       # build again so the page uses them

Tuning a camera (look before you write numbers into story.json):
  python scripts/posters.py --site <name>/site --probe --cam 0,0.2,1.5 --look 0,0,-4 --shot probe.png [--beat 2]
  python scripts/posters.py --site <name>/site --probe --sheet sheet.png           # every beat on one contact sheet

Uses the machine's GPU through headless Chromium when it can (much faster for big splat worlds).
"""
import argparse, sys
from pathlib import Path
import _env  # noqa: F401
from check import serve

GPU_ARGS = ["--use-angle=default", "--enable-gpu", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"]


def shoot(pg, url, path, timeout=180000):
    pg.goto(url, wait_until="load")
    pg.wait_for_function("() => window.__posterReady === true", timeout=timeout)
    pg.wait_for_timeout(300)
    pg.locator("#gl").screenshot(path=str(path))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True)
    ap.add_argument("--story", help="story.json (posters go in its folder/posters)")
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--cam")
    ap.add_argument("--look")
    ap.add_argument("--beat", type=int, default=0)
    ap.add_argument("--shot", default="probe.png")
    ap.add_argument("--sheet")
    ap.add_argument("--only", help="comma list of beat numbers (from 0)")
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    from PIL import Image
    import json
    httpd, base = serve(Path(a.site).resolve())
    html = (Path(a.site) / "index.html").read_text(encoding="utf-8")
    n_beats = html.count('class="beat"')
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=GPU_ARGS)
        desk = br.new_page(viewport={"width": 1600, "height": 1000})
        phone = br.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        if a.probe and not a.sheet:
            q = f"?poster={a.beat}" + (f"&cam={a.cam}&look={a.look}" if a.cam else "")
            shoot(desk, base + q, a.shot)
            print(f"OK   {a.shot}")
        elif a.sheet:
            tiles = []
            for i in range(n_beats):
                f = Path(a.sheet).with_name(f"_b{i}.png")
                shoot(desk, base + f"?poster={i}", f)
                tiles.append(Image.open(f).convert("RGB").resize((640, 400)))
            cols = 3
            rows = (len(tiles) + cols - 1) // cols
            sheet = Image.new("RGB", (cols * 640, rows * 400), "black")
            for k, t in enumerate(tiles):
                sheet.paste(t, ((k % cols) * 640, (k // cols) * 400))
            sheet.save(a.sheet)
            for i in range(n_beats):
                Path(a.sheet).with_name(f"_b{i}.png").unlink(missing_ok=True)
            print(f"OK   {a.sheet}  ({n_beats} beats)")
        else:
            if not a.story:
                sys.exit("Give --story <story.json> so the posters land next to it.")
            out = Path(a.story).resolve().parent / "posters"
            out.mkdir(exist_ok=True)
            only = {int(x) for x in a.only.split(",")} if a.only else None
            for i in range(n_beats):
                if only is not None and i not in only:
                    continue
                for pg, tag, size in ((desk, "desk", (1600, 1000)), (phone, "phone", (780, 1688))):
                    tmp = out / f"_{i}_{tag}.png"
                    shoot(pg, base + f"?poster={i}", tmp)
                    im = Image.open(tmp).convert("RGB").resize(size, Image.LANCZOS)
                    dst = out / f"{i:02d}-{tag}.webp"
                    im.save(dst, "WEBP", quality=72 if tag == "phone" else 76, method=6)
                    tmp.unlink()
                    print(f"OK   {dst.name}  {dst.stat().st_size // 1024} KB")
        br.close()
    httpd.shutdown()


if __name__ == "__main__":
    main()
