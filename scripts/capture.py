#!/usr/bin/env python3
"""
capture.py — record the LIVE world as a real continuous-motion video.

Drives the page's debug hook across scroll 0->1 (one screenshot per step), then
stitches the frames at a target fps with ffmpeg. This is what you feed to the
Gemini jury (analyze.py) — and it's how you prove "it's actual scroll, not stills".

The world template exposes:
  window.__enter()           -> skip the intro gate
  window.__render(p, mx, my) -> render at scroll progress p (0..1) with mouse parallax

Usage:
  python capture.py --url http://localhost:8000/world.html --out motion.mp4 --frames 200

Requires: pip install playwright  &&  playwright install chromium  ;  ffmpeg on PATH.
"""
import argparse, math, os, subprocess, sys, tempfile

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--out", default="motion.mp4")
    ap.add_argument("--frames", type=int, default=200)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--height", type=int, default=760)
    ap.add_argument("--p-start", type=float, default=0.0)
    ap.add_argument("--p-end", type=float, default=1.0)
    ap.add_argument("--settle-ms", type=int, default=2500, help="wait after load for assets/video")
    ap.add_argument("--step-ms", type=int, default=40, help="real time between frames (lets video/CSS animate)")
    a = ap.parse_args()

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("pip install playwright  &&  playwright install chromium")

    frames_dir = tempfile.mkdtemp(prefix="wf_frames_")
    N = a.frames
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True, args=[
            "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
            "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required"])
        pg = b.new_page(viewport={"width": a.width, "height": a.height}, device_scale_factor=1)
        resp = pg.goto(a.url, wait_until="load")
        if resp is not None and resp.status >= 400:
            sys.exit(f"{a.url} answered {resp.status}. Start the server in the folder that holds the page: python -m http.server 8000 --directory <folder>")
        pg.wait_for_timeout(a.settle_ms)
        pg.evaluate("window.__enter && window.__enter()")
        pg.wait_for_timeout(500)
        for i in range(N):
            t = i / (N - 1)
            p = a.p_start + (a.p_end - a.p_start) * (t * t * (3 - 2 * t))  # smoothstep
            mx = 0.5 * math.sin(t * math.pi * 4.0)   # gentle cursor drift -> shows parallax + cursor-tracking
            my = 0.35 * math.sin(t * math.pi * 3.0)
            pg.evaluate("([p,x,y])=>window.__render&&window.__render(p,x,y)", [p, mx, my])
            pg.wait_for_timeout(a.step_ms)
            pg.screenshot(path=os.path.join(frames_dir, f"f{i:04d}.png"))
        b.close()

    cmd = ["ffmpeg", "-y", "-framerate", str(a.fps), "-i", os.path.join(frames_dir, "f%04d.png"),
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "slow",
           "-movflags", "+faststart", a.out]
    subprocess.run(cmd, check=True)
    print("CAPTURED ->", a.out, flush=True)

if __name__ == "__main__":
    main()
