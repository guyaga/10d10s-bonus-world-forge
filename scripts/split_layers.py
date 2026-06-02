#!/usr/bin/env python3
"""
split_layers.py — split a master scene into transparent parallax layers.

Technique: ask GPT Image 2 to KEEP one element and paint everything else flat
magenta #ff00ff, then chroma-key the magenta to transparency. A "rebuild" layer
reconstructs the background with the foreground removed (stays opaque).

Usage:
  python split_layers.py --manifest splits.json

splits.json:
{
  "image_gen": null,                       // optional override of Codex image_gen.py path
  "chroma":    null,                       // optional override of Codex remove_chroma_key.py path
  "size": "2048x1152",
  "jobs": [
    {"image": "assets/approach.png", "type": "keep",
     "prompt": "Keep ONLY the dark foreground cliff and the small silhouetted figure along the bottom-left, exactly as they are. Replace everything else with a flat uniform solid pure magenta #ff00ff fill.",
     "out": "assets/approach_fg.png"},

    {"image": "assets/approach.png", "type": "rebuild",
     "prompt": "Remove the foreground figure and cliff and dim the central glow. Reconstruct one continuous wide landscape filling the frame, same palette, no foreground, no magenta.",
     "out": "assets/approach_bg.png"}
  ]
}

keep  -> edit (keep + magenta) then chroma-key -> transparent PNG
rebuild -> edit only -> opaque PNG
"""
import argparse, json, os, subprocess, sys

CODEX = os.path.expanduser(r"~/.codex/skills/.system/imagegen/scripts")
DEF_IMAGE_GEN = os.environ.get("CODEX_IMAGE_GEN", os.path.join(CODEX, "image_gen.py"))
DEF_CHROMA    = os.environ.get("CODEX_CHROMA",    os.path.join(CODEX, "remove_chroma_key.py"))
MAGENTA_HINT  = " The replaced region must be a perfectly flat uniform solid pure magenta #ff00ff fill with no shadows, gradients or texture."

def edit(image_gen, img, prompt, out, size):
    print("EDIT", os.path.basename(out), flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    subprocess.run(["python", image_gen, "edit", "--model", "gpt-image-2", "--image", img,
                    "--size", size, "--quality", "high", "--no-augment",
                    "--prompt", prompt, "--out", out, "--force"], check=False)

def chroma(chroma_py, raw, out):
    print("KEY ", os.path.basename(out), flush=True)
    subprocess.run(["python", chroma_py, "--input", raw, "--out", out, "--key-color", "#ff00ff",
                    "--soft-matte", "--transparent-threshold", "14", "--opaque-threshold", "210",
                    "--despill", "--force"], check=False)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    a = ap.parse_args()
    m = json.load(open(a.manifest, encoding="utf-8"))
    image_gen = m.get("image_gen") or DEF_IMAGE_GEN
    chroma_py = m.get("chroma") or DEF_CHROMA
    size = m.get("size", "2048x1152")
    if not os.path.exists(image_gen):
        sys.exit(f"image_gen.py not found at {image_gen}")
    for j in m["jobs"]:
        if j["type"] == "keep":
            raw = os.path.join(os.path.dirname(j["out"]), "_" + os.path.basename(j["out"]))
            edit(image_gen, j["image"], j["prompt"] + MAGENTA_HINT, raw, size)
            chroma(chroma_py, raw, j["out"])
        elif j["type"] == "rebuild":
            edit(image_gen, j["image"], j["prompt"], j["out"], size)
        else:
            print("skip unknown type", j.get("type"))
    print("SPLIT DONE", flush=True)

if __name__ == "__main__":
    main()
