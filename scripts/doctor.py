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
line(bool(shutil.which("node")), "Node (video runner)", "Install Node 18+ from https://nodejs.org")
line(bool(shutil.which("ffmpeg")), "ffmpeg (loops, capture)", "Install ffmpeg: " + ("winget install Gyan.FFmpeg" if WIN else "brew install ffmpeg / apt install ffmpeg"))
pw = importlib.util.find_spec("playwright") is not None
line(pw, "playwright (QA capture)", "pip install -r requirements.txt  then  playwright install chromium")
gg = importlib.util.find_spec("google") is not None and importlib.util.find_spec("google.genai") is not None
line(gg, "google-genai (QA jury)", "pip install -r requirements.txt")

print("\nImages (you need one)")
oa = bool(os.environ.get("OPENAI_API_KEY"))
gm = bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))
line(oa, "GPT Image 2.5  OPENAI_API_KEY " + ("set" if oa else "not set"), optional=True)
line(gm, "Nano Banana 3  GEMINI_API_KEY " + ("set" if gm else "not set") + "  (also the QA jury and the one-call layer split)", optional=True)
if not (oa or gm):
    nxt.append("Images: make a Gemini key at https://aistudio.google.com/apikey (billing on) and/or an OpenAI key at "
               "https://platform.openai.com/api-keys (verify the organisation for GPT Image). Put them in " + str(ROOT / ".env"))
elif not gm:
    nxt.append("Optional: add GEMINI_API_KEY for the QA jury and the one-call Nano Banana 3 layer split")
codex = shutil.which("codex")
if codex:
    sys.stdout.flush()
    r = subprocess.run([codex, "login", "status"], capture_output=True, text=True, shell=WIN)
    print(f"{'OK  ' if r.returncode == 0 else '..  '}Codex CLI {'logged in' if r.returncode == 0 else 'found, not logged in'} "
          "(optional: the gpt2-image skill can make scenes through your ChatGPT plan)")

mk = bool(os.environ.get("MESHY_API_KEY"))
line(mk, "Meshy (optional 3D centerpiece) MESHY_API_KEY " + ("set" if mk else "not set"), optional=True)

print("\nVideo (optional: a world works from stills too)")
sys.stdout.flush()
if shutil.which("node"):
    subprocess.run(["node", str(ROOT / "setup.mjs")])
print()
if nxt:
    print("Next steps:\n- " + "\n- ".join(nxt))
else:
    print("Ready. Ask Claude: \"Forge a world\" and answer the four questions.")
print(f"\nKeys file: {ROOT / '.env'}  (copy .env.example to .env). Keys are never printed.")
