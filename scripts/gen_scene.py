#!/usr/bin/env python3
"""
gen_scene.py — generate wide 16:9 master scenes with GPT Image 2 via the Codex CLI.

GPT Image 2 honors EXACT sizes only through the Codex CLI image_gen.py (with --no-augment),
not the built-in image tool. This wraps it.

Usage:
  # single scene
  python gen_scene.py --out approach.png --prompt "ACT 1 ..." [--style "..."] [--size 2048x1152]

  # batch from a manifest (recommended)
  python gen_scene.py --manifest scenes.json

scenes.json:
{
  "size": "2048x1152",
  "quality": "high",
  "out_dir": "assets",
  "style": "Cinematic concept-art master scene, epic dark fantasy, painterly photorealistic, wide 16:9, no text. STRICT ember palette: obsidian #0a0706, molten #ff4a1c, ember gold #ffb347. Clear separable foreground/midground/background depth layers for parallax.",
  "scenes": [
    {"name": "approach.png", "prompt": "ACT 1 - THE ASCENT: a tiny hooded figure on a cliff, a colossal volcanic caldera and a glowing lair-mouth..."},
    {"name": "eye.png",      "prompt": "EXTREME CLOSE-UP of a colossal dragon EYE, molten iris, vertical slit pupil dead center, obsidian scales..."}
  ]
}

Set CODEX_IMAGE_GEN to your Codex image_gen.py path, or edit the default below.
Needs OPENAI_API_KEY (Codex handles auth) and a verified OpenAI org for gpt-image-2.
"""
import argparse, json, os, subprocess, sys

DEFAULT_IMAGE_GEN = os.environ.get(
    "CODEX_IMAGE_GEN",
    os.path.expanduser(r"~/.codex/skills/.system/imagegen/scripts/image_gen.py"),
)

def generate(image_gen, out, prompt, size, quality):
    print(f"=== {os.path.basename(out)} ===", flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    r = subprocess.run(
        ["python", image_gen, "generate", "--model", "gpt-image-2",
         "--size", size, "--quality", quality, "--no-augment",
         "--prompt", prompt, "--out", out, "--force"],
        capture_output=True, text=True,
    )
    tail = ((r.stdout or "")[-200:] + (r.stderr or "")[-200:]).strip()
    print(tail, flush=True)
    return r.returncode == 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest")
    ap.add_argument("--out")
    ap.add_argument("--prompt")
    ap.add_argument("--style", default="")
    ap.add_argument("--size", default="2048x1152")
    ap.add_argument("--quality", default="high")
    ap.add_argument("--image-gen", default=DEFAULT_IMAGE_GEN)
    a = ap.parse_args()

    if not os.path.exists(a.image_gen):
        sys.exit(f"Codex image_gen.py not found at {a.image_gen}. Set --image-gen or $CODEX_IMAGE_GEN.")

    if a.manifest:
        m = json.load(open(a.manifest, encoding="utf-8"))
        out_dir = m.get("out_dir", "assets")
        style = m.get("style", "")
        size = m.get("size", a.size)
        quality = m.get("quality", a.quality)
        ok = 0
        for s in m["scenes"]:
            out = os.path.join(out_dir, s["name"])
            if generate(a.image_gen, out, (style + " " + s["prompt"]).strip(), size, quality):
                ok += 1
        print(f"DONE {ok}/{len(m['scenes'])} scenes", flush=True)
    else:
        if not (a.out and a.prompt):
            sys.exit("Provide --manifest, or both --out and --prompt.")
        generate(a.image_gen, a.out, (a.style + " " + a.prompt).strip(), a.size, a.quality)

if __name__ == "__main__":
    main()
