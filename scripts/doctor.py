#!/usr/bin/env python3
"""
doctor.py - checks what World Forge can use on this machine and prints the next step in plain words.
Free: makes no paid calls. Keys are never printed.

  python scripts/doctor.py
"""
import importlib.util, os, shutil, subprocess, sys
from pathlib import Path
import _env  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
WIN = os.name == "nt"
nxt = []

def line(ok, what, fix=None, optional=False):
    print(f"{'OK  ' if ok else ('..  ' if optional else '--  ')}{what}")
    if not ok and fix:
        nxt.append(fix)

print("Tools")
line(sys.version_info >= (3, 9), f"Python {sys.version.split()[0]}", "Install Python 3.9 or newer")
line(bool(shutil.which("node")), "Node (3D tools through npx, the video runner)", "Install Node 18+ from https://nodejs.org")
line(bool(shutil.which("ffmpeg")), "ffmpeg (clips for the web, recordings)", "Install ffmpeg: " + ("winget install Gyan.FFmpeg" if WIN else "brew install ffmpeg / apt install ffmpeg"))
try:
    from PIL import features
    av = features.check("avif")
    line(av, "Pillow with AVIF (responsive images)", "pip install -U pillow  (11.3 or newer writes AVIF)")
except ImportError:
    line(False, "Pillow (responsive images)", "pip install -r requirements.txt")
pw = importlib.util.find_spec("playwright") is not None
line(pw, "playwright (boards, screenshots, scroll recordings)", "pip install -r requirements.txt  then  playwright install chromium")
gg = importlib.util.find_spec("google") is not None and importlib.util.find_spec("google.genai") is not None
line(gg, "google-genai (the Gemini Helium review)", "pip install -r requirements.txt")
line(bool(shutil.which("npx")), "npx (Lighthouse runs through it, nothing to install)", "Install Node 18+ from https://nodejs.org", optional=True)

try:
    import numpy  # noqa: F401
    line(True, "numpy (the splat world map)")
except ImportError:
    line(False, "numpy (the splat world map)", "pip install -r requirements.txt", optional=True)

print("\n3D worlds and models (Splat Flight, Product Orbit)")
fal = bool(os.environ.get("FAL_KEY"))
gm_cli = shutil.which("genmedia")
line(fal, "fal  FAL_KEY " + ("set: splat worlds ($0.50) and product models ($0.30) work" if fal else "not set"),
     "3D: make a fal key at https://fal.ai/dashboard/keys and put FAL_KEY=... in " + str(ROOT / ".env")
     + " (needed for AI splat worlds and GLB models; a phone scan or your own GLB needs no key)", optional=True)
if gm_cli:
    print("OK  fal CLI (genmedia) found: it can also run the same endpoints by hand")
print("..  Free routes need no key: a phone scan (Scaniverse, Polycam) for a splat, your own GLB/CAD export for a product")

print("\nImages (for the image engines and the product photo; you need one)")
oa = bool(os.environ.get("OPENAI_API_KEY"))
gm = bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))
line(oa, "GPT Image 2.5  OPENAI_API_KEY " + ("set" if oa else "not set"), optional=True)
line(gm, "Nano Banana 3  GEMINI_API_KEY " + ("set" if gm else "not set") + "  (also the layer split and the Gemini review)", optional=True)
if not (oa or gm):
    nxt.append("Images: make a Gemini key at https://aistudio.google.com/apikey (billing on) and/or an OpenAI key at "
               "https://platform.openai.com/api-keys (verify the organisation for GPT Image). Put them in " + str(ROOT / ".env"))
elif not gm:
    nxt.append("Optional: add GEMINI_API_KEY for the Gemini review and the one-call Nano Banana 3 layer split")
codex = shutil.which("codex")
if codex:
    sys.stdout.flush()
    r = subprocess.run([codex, "login", "status"], capture_output=True, text=True, shell=WIN)
    print(f"{'OK  ' if r.returncode == 0 else '..  '}Codex CLI {'logged in' if r.returncode == 0 else 'found, not logged in'} "
          "(optional: the gpt2-image skill can make scenes through your ChatGPT plan)")

print("\nPreview link (Netlify draft)")
nl = shutil.which("netlify")
if nl:
    sys.stdout.flush()
    r = subprocess.run([nl, "status"], capture_output=True, text=True, encoding="utf-8", errors="replace", shell=WIN)
    logged = "Current Netlify User" in ((r.stdout or "") + (r.stderr or "")) or "Email" in ((r.stdout or "") + (r.stderr or ""))
    line(logged, "Netlify CLI " + ("logged in" if logged else "found, not logged in"), "Netlify: log in once in your own terminal: netlify login  (a browser opens)")
else:
    line(False, "Netlify CLI", "Netlify (for the preview link): npm i -g netlify-cli  then  netlify login  (a browser opens). Or skip it: the site also works from a local folder.", optional=True)

bk = Path.home() / ".claude" / "brand-kits"
has_bk = bk.is_dir() and any(bk.glob("*/brand.json"))
line(has_bk, "Brand Kit " + ("found: the story uses its colours, fonts and logo" if has_bk else "not found (optional: the brand-kit skill saves one)"), optional=True)

print("\nVideo (optional: a story works from stills too)")
sys.stdout.flush()
if shutil.which("node"):
    subprocess.run(["node", str(ROOT / "setup.mjs")])
print()
if nxt:
    print("Next steps:\n- " + "\n- ".join(nxt))
else:
    print("Ready. Ask Claude: \"Make a scroll story for <your product, service or idea>\".")
if not nxt or not fal:
    print("A free first try (no keys): python scripts/build_world.py --story examples/field-demo/story.json --out field-demo-site, then python scripts/check.py --site field-demo-site --serve")
print(f"\nKeys file: {ROOT / '.env'}  (copy .env.example to .env). Keys are never printed.")
