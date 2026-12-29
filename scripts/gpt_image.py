#!/usr/bin/env python3
"""
gpt_image.py - one small caller for OpenAI GPT Image 2.5, used through images.py.

Needs OPENAI_API_KEY (in the environment or the skill's .env) and an OpenAI organisation verified for GPT Image.
No packages to install. IMAGE_MODEL changes the model: gpt-image-2.5-sunburst (default, best),
gpt-image-2.5-flare (quicker and cheaper, good for drafts).
Sizes: both sides a multiple of 16, long side up to 3840. Quality: low | medium | high.
"""
import base64, json, mimetypes, os, sys, urllib.error, urllib.request, uuid
import _env  # noqa: F401  (loads .env)

API = "https://api.openai.com/v1/images/"

def model():
    return os.environ.get("IMAGE_MODEL", "gpt-image-2.5-sunburst")

def make(prompt, out, size="2048x1152", quality="high", image=None, transparent=False):
    """Write one PNG to `out`. With `image`, edit that picture. Returns True when it worked."""
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        sys.exit("OPENAI_API_KEY is not set. Put it in the .env file in the skill folder, or use IMAGE_ENGINE=nb3 with GEMINI_API_KEY.")
    fields = {"model": model(), "prompt": prompt, "size": size, "quality": quality, "output_format": "png"}
    if transparent:
        fields["background"] = "transparent"
    if image:
        b = uuid.uuid4().hex
        parts = [f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode("utf-8") for k, v in fields.items()]
        kind = mimetypes.guess_type(image)[0] or "image/png"
        with open(image, "rb") as f:
            parts.append(f'--{b}\r\nContent-Disposition: form-data; name="image[]"; filename="image"\r\nContent-Type: {kind}\r\n\r\n'.encode() + f.read() + b"\r\n")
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
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    with open(out, "wb") as f:
        f.write(base64.b64decode(r["data"][0]["b64_json"]))
    print(f"OK   {out}  ({model()}, {size}, {quality})", flush=True)
    return True
