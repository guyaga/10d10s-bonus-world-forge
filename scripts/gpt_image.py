#!/usr/bin/env python3
"""
gpt_image.py - one small caller for OpenAI GPT Image 2.5, used through images.py.

Needs OPENAI_API_KEY (in the environment or the skill's .env) and an OpenAI organisation verified for GPT Image.
No packages to install. IMAGE_MODEL changes the model: gpt-image-2.5-sunburst (default, best),
gpt-image-2.5-flare (quicker and cheaper, good for drafts).
Sizes: both sides a multiple of 16, long side up to 3840. Quality: low | medium | high.
Reference images (product photo, chosen key frame, character) go in `image` as a path or a list of paths.
Billing (OpenAI, checked 20.12.2026): $5 / M text tokens in, $8 / M image tokens in, $30 / M image tokens out.
"""
import base64, json, mimetypes, os, sys, urllib.error, urllib.request, uuid
import _env  # noqa: F401  (loads .env)

API = "https://api.openai.com/v1/images/"
RATES = {"text_in": 5.0, "image_in": 8.0, "image_out": 30.0}

def model():
    return os.environ.get("IMAGE_MODEL", "gpt-image-2.5-sunburst")

def estimate(size="2048x1152", quality="high", refs=0):
    """Rough price before the call, in dollars. The real cost is printed after it."""
    w, h = (int(x) for x in size.lower().split("x"))
    mp = w * h / 1e6
    per_mp = {"low": 0.003, "medium": 0.008, "high": 0.025}.get(quality, 0.025)  # calibrated on real calls, Dec 2026
    flare = 0.6 if "flare" in model() else 1.0
    return round(mp * per_mp * flare + refs * 0.004, 3)

def _cost(u):
    if not u:
        return None
    d = u.get("input_tokens_details") or {}
    text = d.get("text_tokens", u.get("input_tokens", 0))
    img = d.get("image_tokens", 0)
    return (text * RATES["text_in"] + img * RATES["image_in"] + u.get("output_tokens", 0) * RATES["image_out"]) / 1e6

def make(prompt, out, size="2048x1152", quality="high", image=None, transparent=False):
    """Write one PNG to `out`. With `image` (a path or a list of paths), edit / follow those pictures. Returns True when it worked."""
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        sys.exit("OPENAI_API_KEY is not set. Put it in the .env file in the skill folder, or use IMAGE_ENGINE=nb3 with GEMINI_API_KEY.")
    fields = {"model": model(), "prompt": prompt, "size": size, "quality": quality, "output_format": "png"}
    if transparent:
        fields["background"] = "transparent"
    images = [image] if isinstance(image, str) else list(image or [])
    if images:
        b = uuid.uuid4().hex
        parts = [f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode("utf-8") for k, v in fields.items()]
        for i, p in enumerate(images):
            kind = mimetypes.guess_type(p)[0] or "image/png"
            with open(p, "rb") as f:
                parts.append(f'--{b}\r\nContent-Disposition: form-data; name="image[]"; filename="ref{i}"\r\nContent-Type: {kind}\r\n\r\n'.encode() + f.read() + b"\r\n")
        body, ctype, url = b"".join(parts) + f"--{b}--\r\n".encode(), f"multipart/form-data; boundary={b}", API + "edits"
    else:
        body, ctype, url = json.dumps(fields).encode("utf-8"), "application/json", API + "generations"
    req = urllib.request.Request(url, body, {"Authorization": "Bearer " + key, "Content-Type": ctype})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=600))
    except urllib.error.HTTPError as e:
        msg = e.read().decode("utf-8", "replace")[:300]
        hint = " (verify your OpenAI organisation for GPT Image at platform.openai.com/settings/organization)" if e.code == 403 else ""
        print(f"FAIL {os.path.basename(out)}: {e.code}{hint} {msg}", flush=True)
        return False
    except Exception as e:  # timeouts, dropped connections
        print(f"FAIL {os.path.basename(out)}: {e}", flush=True)
        return False
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    with open(out, "wb") as f:
        f.write(base64.b64decode(r["data"][0]["b64_json"]))
    c = _cost(r.get("usage"))
    print(f"OK   {out}  ({model()}, {size}, {quality}{f', {len(images)} refs' if images else ''}{f', ${c:.3f}' if c is not None else ''})", flush=True)
    return True
