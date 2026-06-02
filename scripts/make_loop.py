#!/usr/bin/env python3
"""
make_loop.py — turn a generated clip into a seamless background loop with ffmpeg.

Modes:
  crossfade  (default) — blend the end back into the start. Best for directional motion
                         (fire breath, swirling portals). Output = duration - xfade.
  pingpong   — forward + reversed. Perfectly seamless, but reversed directional motion
               looks unnatural (flame retracting). Great for embers / water / glow.

Usage:
  python make_loop.py --in dragon_fire.mp4 --out dragon_fire_loop.mp4 --mode crossfade --xfade 0.8
  python make_loop.py --in embers.mp4       --out embers_loop.mp4      --mode pingpong
"""
import argparse, subprocess, sys, json

def dur(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    return float(out)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--mode", choices=["crossfade", "pingpong"], default="crossfade")
    ap.add_argument("--xfade", type=float, default=0.8)
    ap.add_argument("--fps", type=int, default=24)
    a = ap.parse_args()

    if a.mode == "pingpong":
        fc = (f"[0:v]fps={a.fps},split[x][y];[y]reverse[r];[x][r]concat=n=2:v=1,format=yuv420p[v]")
    else:
        d = dur(a.inp)
        x = a.xfade
        body = round(d - x, 2)
        off = round(d - 2 * x, 2)
        # xfade requires constant frame rate -> force fps on both segments
        fc = (f"[0:v]split[a][b];"
              f"[a]trim=0:{body},setpts=PTS-STARTPTS,fps={a.fps}[bd];"
              f"[b]trim=0:{x},setpts=PTS-STARTPTS,fps={a.fps}[hd];"
              f"[bd][hd]xfade=transition=fade:duration={x}:offset={off},format=yuv420p[v]")

    cmd = ["ffmpeg", "-y", "-i", a.inp, "-filter_complex", fc, "-map", "[v]", "-an",
           "-c:v", "libx264", "-crf", "20", "-preset", "slow", "-movflags", "+faststart", a.out]
    print(" ".join(cmd), flush=True)
    r = subprocess.run(cmd)
    if r.returncode != 0:
        sys.exit("ffmpeg failed")
    print("LOOP:", a.out, "dur", round(dur(a.out), 2), flush=True)

if __name__ == "__main__":
    main()
