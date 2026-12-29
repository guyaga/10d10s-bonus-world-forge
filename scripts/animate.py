#!/usr/bin/env python3
"""
animate.py - bring a generated still to life with image-to-video (first frame = your scene).

It hands the job to the shared video runner in this skill (video.mjs): Seedance 2.6, 2.6 Flash, 2.5,
Happy Wan or Kling 4.5 on Pika, fal or Higgsfield, whichever you have connected (check: node setup.mjs).
It ALWAYS shows the price first and sends nothing. Add --yes only after the user said yes.
A --name that was already sent is never sent again: collect it with  node video.mjs status --out <dir>.

Usage:
  python animate.py --image assets/reveal_bg.png \
    --prompt "the dragon stays locked in place and breathes fire, embers swirl, camera static" \
    --duration 5 --model seedance-2.6-flash --name dragon_fire --out clips          # price only
  ... same command ... --yes                                                          # make it

Draft first: seedance-2.6-flash at 720p (about $0.07 a second on Pika), or seedance-2.5 / kling-4.5 at 480p.
Final: seedance-2.6 at 720p or 1080p. Then loop it:
  python make_loop.py --in clips/dragon_fire.mp4 --out assets/dragon_fire_loop.mp4 --mode crossfade

Locked-camera prompts loop best: keep the subject still, let only fire/embers/water/glow move.
Photoreal human faces are often refused as a first frame by Seedance; keep heroes as silhouettes.
"""
import argparse, os, re, shutil, subprocess, sys
from pathlib import Path

RUNNER = Path(__file__).resolve().parent.parent / "video.mjs"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True, help="first frame (your generated scene)")
    ap.add_argument("--end", help="optional last frame")
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--duration", type=int, default=5)
    ap.add_argument("--aspect", default="16:9")
    ap.add_argument("--resolution", default="720p")
    ap.add_argument("--model", default="seedance-2.6-flash", help="seedance-2.6 | seedance-2.6-flash | seedance-2.5 | happy-wan | kling-4.5")
    ap.add_argument("--provider", default="auto", help="auto (cheapest connected) | pika | fal | higgsfield")
    ap.add_argument("--name", help="shot name, becomes <name>.mp4 (default: from --out)")
    ap.add_argument("--out", default="clips", help="folder for clips (an .mp4 path also works: its folder and name are used)")
    ap.add_argument("--no-audio", action="store_true")
    ap.add_argument("--yes", action="store_true", help="really send it (only after the user approved the price)")
    a = ap.parse_args()

    if not shutil.which("node"):
        sys.exit("Node 18+ is needed for the video runner: https://nodejs.org")
    out, name = a.out, a.name
    if out.lower().endswith(".mp4"):
        name = name or Path(out).stem
        out = str(Path(out).parent or ".")
    name = re.sub(r"[^A-Za-z0-9_-]", "_", name or Path(a.image).stem + "_anim")
    cmd = ["node", str(RUNNER), "run", "--model", a.model, "--start", a.image, "--prompt", a.prompt,
           "--duration", str(a.duration), "--resolution", a.resolution, "--aspect", a.aspect,
           "--provider", a.provider, "--name", name, "--out", out]
    if a.end:
        cmd += ["--end", a.end]
    if a.no_audio:
        cmd.append("--no-audio")
    if a.yes:
        cmd.append("--yes")
    sys.exit(subprocess.run(cmd).returncode)

if __name__ == "__main__":
    main()
