#!/usr/bin/env python3
"""
make_model.py - a real 3D model (GLB) of the product from one photo, for the Product Orbit engine.
Prints the price and sends nothing until --yes.

  python scripts/make_model.py --image <story>/raw/product.png --out <story>/assets --name product
  python scripts/make_model.py --image ... --out ... --name product --yes
  python scripts/make_model.py --image ... --out ... --name product --resume     # collect a stopped wait, never resent

Routes (fal, FAL_KEY or the genmedia CLI login):
  trellis    fal-ai/trellis-2                  $0.30   default: clean shape, baked texture, 30k vertices for the web
  hunyuan    fal-ai/hunyuan3d-v3/image-to-3d   $0.90   PBR materials, optional side/back photos
Other ways to get a GLB, no script needed: the member's own CAD/GLB export, Meshy (meshy.ai, the meshy-3d
skill or its MCP: image to 3D, download GLB), Polycam or Scaniverse photo scans, Sketchfab downloads with a licence.
Best input: the product alone, whole, on a plain light background, three-quarter view.
Then shrink it for the web: npx -y @gltf-transform/cli optimize in.glb out.glb --compress draco --texture-compress webp
"""
import argparse, json, shutil, subprocess, sys
from pathlib import Path
import _env  # noqa: F401
import fal_queue as fq

ROUTES = {
    "trellis": ("fal-ai/trellis-2", 0.30, lambda url: {"image_url": url, "resolution": 1024, "decimation_target": 30000, "texture_size": 2048}),
    "hunyuan": ("fal-ai/hunyuan3d-v3/image-to-3d", 0.90, lambda url: {"input_image_url": url, "face_count": 60000, "enable_pbr": True}),
}


def optimize(src, dst):
    npx = shutil.which("npx")
    if not npx:
        shutil.copy(src, dst)
        return False
    r = subprocess.run([npx, "-y", "@gltf-transform/cli@4", "optimize", str(src), str(dst), "--compress", "meshopt",
                        "--texture-compress", "webp", "--texture-size", "2048"], capture_output=True, text=True, encoding="utf-8", errors="replace", shell=sys.platform == "win32")
    if r.returncode != 0 or not Path(dst).exists():
        shutil.copy(src, dst)
        return False
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--name", default="product")
    ap.add_argument("--route", choices=ROUTES, default="trellis")
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    endpoint, price, build = ROUTES[a.route]
    out = Path(a.out)
    if not (a.yes or a.resume):
        print(f"PRICE  1 model with {endpoint}: about ${price:.2f} (fal list price, Dec 2026). Nothing sent.")
        print("       Run the same command with --yes after the member says yes.")
        return
    if a.resume:
        jobs = json.loads((out / "fal_jobs.json").read_text())
        job = jobs[f"model-{a.name}"]
    else:
        url = fq.upload(a.image)
        job = fq.submit(endpoint, build(url), out, f"model-{a.name}")
    res = fq.wait(job)
    glb = res.get("model_glb", {}).get("url") or next((u for _, u, _ in fq.find_urls(res) if ".glb" in u), None)
    if not glb:
        sys.exit("No GLB in the result: " + json.dumps(res)[:400])
    raw = fq.download(glb, out / f"{a.name}_raw.glb")
    final = out / f"{a.name}.glb"
    squeezed = optimize(raw, final)
    print(f"OK   {final}  ({final.stat().st_size // 1024} KB{', optimised with gltf-transform' if squeezed else ''})  spent about ${price:.2f}")


if __name__ == "__main__":
    main()
