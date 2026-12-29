"""
images.py - picks the image engine for gen_scene.py and split_layers.py.

IMAGE_ENGINE (env, or --engine on the scripts):
  openai  GPT Image 2.5 (OPENAI_API_KEY). Sunburst by default; IMAGE_MODEL=gpt-image-2.5-flare for fast drafts.
  nb3     Nano Banana 3 (GEMINI_API_KEY). Also does the one-call layer split.
  auto    (default) openai if OPENAI_API_KEY is set, else nb3.
"""
import os, sys
import _env  # noqa: F401

def engine(choice=None):
    e = (choice or os.environ.get("IMAGE_ENGINE") or "auto").lower()
    if e == "auto":
        e = "openai" if os.environ.get("OPENAI_API_KEY") else "nb3" if (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")) else None
    if e not in ("openai", "nb3"):
        sys.exit("No image key found. Set OPENAI_API_KEY (GPT Image 2.5) or GEMINI_API_KEY (Nano Banana 3). Run: python scripts/doctor.py")
    return e

def maker(choice=None):
    if engine(choice) == "openai":
        from gpt_image import make
    else:
        from nb3 import make
    return make

def estimator(choice=None):
    if engine(choice) == "openai":
        from gpt_image import estimate
    else:
        from nb3 import estimate
    return estimate
