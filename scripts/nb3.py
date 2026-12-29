#!/usr/bin/env python3
"""
nb3.py - Google's Nano Banana 3 (gemini-nano-banana-3) through the Gemini Interactions API, used through images.py.

Needs GEMINI_API_KEY with billing on (image models have no free tier). No packages to install.
Price (Google, checked 29.12.2026): about $0.034 at 1K, $0.05 at 2K, $0.11 at 4K, plus a little for thinking.

Two jobs:
  make()   - generate or edit one picture (real transparency with transparent=True)
  layers() - split one picture into a clean background (layer0) + 2-5 transparent layers in ONE call.
             This is the best parallax split: every layer stays at its exact original position.
"""
import base64, json, mimetypes, os, sys, time, urllib.error, urllib.request
import _env  # noqa: F401  (loads .env)

API = "https://generativelanguage.googleapis.com/v1beta/interactions"
MODEL = "gemini-nano-banana-3"

def _shape(size):
    """'2048x1152' -> ('16:9', '2K'). Any WxH works; the ratio is snapped to the nearest standard one."""
    w, h = (int(x) for x in size.lower().split("x"))
    ratios = {"16:9": 16 / 9, "9:16": 9 / 16, "1:1": 1, "4:3": 4 / 3, "3:4": 3 / 4, "21:9": 21 / 9, "3:2": 1.5, "2:3": 2 / 3}
    ratio = min(ratios, key=lambda k: abs(ratios[k] - w / h))
    side = max(w, h)
    return ratio, ("1K" if side <= 1600 else "2K" if side <= 2560 else "4K")

def _image(path):
    with open(path, "rb") as f:
        return {"type": "image", "mime_type": mimetypes.guess_type(path)[0] or "image/png", "data": base64.b64encode(f.read()).decode()}

def _call(body):
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        sys.exit("GEMINI_API_KEY is not set. Make one at https://aistudio.google.com/apikey (turn billing on), and put it in the skill's .env.")
    for attempt in range(1, 5):
        req = urllib.request.Request(API, json.dumps(body).encode(), {"content-type": "application/json", "x-goog-api-key": key})
        try:
            return json.load(urllib.request.urlopen(req, timeout=900))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 503) and attempt < 4:
                time.sleep(4 * attempt)
                continue
            hint = {402: " (prepaid credit used up: AI Studio > Billing)", 403: " (the key has no billing: image models have no free tier)"}.get(e.code, "")
            print(f"FAIL nb3 {e.code}{hint} {e.read().decode('utf-8', 'replace')[:300]}", flush=True)
            return None

def _images(j):
    out = []
    def walk(o):
        if isinstance(o, dict):
            if o.get("type") == "thought":
                return
            if o.get("type") == "image" and o.get("data"):
                out.append(o["data"]); return
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(j.get("steps") or j.get("outputs") or j)
    return out

def _cost(j):
    u = j.get("usage") or {}
    img = next((m.get("tokens", 0) for m in u.get("output_tokens_by_modality", []) if m.get("modality") == "image"), u.get("total_output_tokens", 0))
    other = u.get("total_output_tokens", 0) - img + u.get("total_thought_tokens", 0)
    return (u.get("total_input_tokens", 0) * 1.5 + other * 7.5 + img * 30) / 1e6

def estimate(size="2048x1152", quality="high", refs=0):
    """Rough price before the call, in dollars."""
    res = _shape(size)[1]
    return round({"1K": 0.034, "2K": 0.05, "4K": 0.11}[res] + refs * 0.002 + (0.01 if quality == "high" else 0.005), 3)

def make(prompt, out, size="2048x1152", quality="high", image=None, transparent=False):
    """`image` is a path or a list of paths (up to 14 references: product, chosen key frame, character)."""
    ratio, res = _shape(size)
    images = [image] if isinstance(image, str) else list(image or [])
    inp = [_image(p) for p in images] + [{"type": "text", "text": prompt}]
    fmt = {"type": "image", "mime_type": "image/png", "image_size": res, "aspect_ratio": ratio}
    if transparent:
        fmt["background"] = "transparent"
    j = _call({"model": MODEL, "input": inp if images else prompt, "response_format": fmt,
               "generation_config": {"thinking_level": "high" if quality == "high" else "medium"}})
    imgs = _images(j) if j else []
    if not imgs:
        print(f"FAIL {os.path.basename(out)}: no image came back", flush=True)
        return False
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    with open(out, "wb") as f:
        f.write(base64.b64decode(imgs[-1]))
    print(f"OK   {out}  (nano-banana-3, {ratio} {res}, ~${_cost(j):.3f})", flush=True)
    return True

def layers(image, prompt, out_stem, size="2048x1152"):
    """Split `image` into <out_stem>_layer0.png (clean background) + _layer1.. (transparent, in order). Returns the files."""
    ratio, res = _shape(size)
    prompt = prompt.strip() + " Keep every layer at its exact original pixel position and scale (do not re-center, enlarge or crop any layer)."
    j = _call({"model": MODEL, "input": [_image(image), {"type": "text", "text": prompt}],
               "response_format": {"type": "image", "mime_type": "image/png", "image_size": res, "aspect_ratio": ratio},
               "generation_config": {"thinking_level": "high"}})
    imgs = _images(j) if j else []
    if len(imgs) < 2:
        print(f"FAIL {os.path.basename(out_stem)}: expected several layers, got {len(imgs)}", flush=True)
        return []
    os.makedirs(os.path.dirname(os.path.abspath(out_stem)) or ".", exist_ok=True)
    files = []
    for i, d in enumerate(imgs):
        f = f"{out_stem}_layer{i}.png"
        with open(f, "wb") as fh:
            fh.write(base64.b64decode(d))
        files.append(f)
    print(f"OK   {len(files)} layers -> {out_stem}_layer0..{len(files) - 1}.png  (~${_cost(j):.3f})", flush=True)
    return files
