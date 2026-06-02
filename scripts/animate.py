#!/usr/bin/env python3
"""
animate.py — bring a generated still to life with image-to-video.

First frame = your generated scene (e.g. the reveal background, or the centerpiece).
Locked-camera prompts loop best: keep the subject still, let only fire/embers/water/glow move.

Backends (auto-routes on available keys, override with --backend):
  seedance  -> ByteDance Seedance 2.0 via Runware ($RUNWARE_API_KEY). Best motion + native audio.
               If the `seedance-make-video` skill is installed it is used (deluxe path).
  fal       -> Kling image-to-video via fal.ai ($FAL_KEY). Excellent, widely available fallback.

Usage:
  python animate.py --image reveal_bg.png \
    --prompt "the dragon stays locked in place and breathes fire, embers swirl, camera static" \
    --duration 6 --backend auto --out dragon_fire.mp4

Then loop it:  python make_loop.py --in dragon_fire.mp4 --out dragon_fire_loop.mp4 --mode crossfade

Notes:
  - Seedance's input filter rejects photoreal human FACES (use silhouettes, or the kie.ai route).
  - Other fal i2v models (Hailuo, Luma, Runway) work the same way — swap FAL_MODEL.
"""
import argparse, os, sys, time, base64, urllib.request, json

SEEDANCE_SKILL = os.path.expanduser(r"~/.claude/skills/seedance-make-video/bin/make_video.py")
FAL_MODEL = os.environ.get("FAL_MODEL", "fal-ai/kling-video/v2.5-turbo/pro/image-to-video")

def _download(url, out):
    urllib.request.urlretrieve(url, out)
    print("done:", out, flush=True)

def via_seedance_skill(args):
    import subprocess
    cmd = ["python", SEEDANCE_SKILL, args.prompt, "--frame-first", args.image,
           "--duration", str(args.duration), "--resolution", args.resolution,
           "--model", "full", "--aspect", args.aspect]
    print("[seedance-skill]", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=False)
    print("Check D:/Seedance Outputs/ (or the skill's --output-dir) for the mp4.", flush=True)

def via_runware(args):
    """Minimal direct Runware call (used if the seedance skill isn't installed)."""
    key = os.environ["RUNWARE_API_KEY"]
    import uuid
    with open(args.image, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    task_uuid = str(uuid.uuid4())
    body = [{
        "taskType": "videoInference", "taskUUID": task_uuid,
        "model": "bytedance:seedance@2.0", "positivePrompt": args.prompt,
        "duration": int(args.duration), "width": 1280, "height": 720,
        "frameImages": [{"inputImage": "data:image/png;base64," + b64, "frame": "first"}],
    }]
    req = urllib.request.Request("https://api.runware.ai/v1",
        data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    print("[runware] submitting seedance@2.0 ...", flush=True)
    resp = json.load(urllib.request.urlopen(req))
    url = None
    for d in resp.get("data", []):
        url = d.get("videoURL") or url
    if not url:
        sys.exit("Runware returned no videoURL: " + json.dumps(resp)[:400])
    _download(url, args.out)

def via_fal(args):
    """Kling (or any) image-to-video via fal.ai."""
    try:
        import fal_client
    except ImportError:
        sys.exit("pip install fal-client  (and set FAL_KEY)")
    with open(args.image, "rb") as f:
        data_url = "data:image/png;base64," + base64.b64encode(f.read()).decode()
    print(f"[fal] {FAL_MODEL} ...", flush=True)
    result = fal_client.subscribe(FAL_MODEL, arguments={
        "prompt": args.prompt,
        "image_url": data_url,
        "duration": str(args.duration),
        "aspect_ratio": args.aspect,
    }, with_logs=True)
    url = (result.get("video") or {}).get("url") if isinstance(result.get("video"), dict) else result.get("video")
    if not url:
        sys.exit("fal returned no video url: " + json.dumps(result)[:400])
    _download(url, args.out)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True, help="first frame (your generated scene)")
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--duration", type=int, default=6)
    ap.add_argument("--aspect", default="16:9")
    ap.add_argument("--resolution", default="720p")
    ap.add_argument("--backend", choices=["auto", "seedance", "fal"], default="auto")
    ap.add_argument("--out", default="animated.mp4")
    a = ap.parse_args()

    backend = a.backend
    if backend == "auto":
        backend = "seedance" if os.environ.get("RUNWARE_API_KEY") else ("fal" if os.environ.get("FAL_KEY") else None)
    if not backend:
        sys.exit("No backend. Set RUNWARE_API_KEY (Seedance) or FAL_KEY (Kling via fal), or pass --backend.")

    if backend == "seedance":
        if os.path.exists(SEEDANCE_SKILL):
            via_seedance_skill(a)
        else:
            via_runware(a)
    else:
        via_fal(a)

if __name__ == "__main__":
    main()
