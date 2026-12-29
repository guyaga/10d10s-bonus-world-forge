#!/usr/bin/env python3
"""
board.py - one picture to show the member at an approval stop. Free and local.

  python scripts/board.py --directions mystory/directions.json --out mystory/board_directions.png   # step 3
  python scripts/board.py --story mystory/story.json --out mystory/board_visuals.png                # step 4

directions.json: {"directions": [{"name": "A - Tide glass", "image": "assets/dir_a.png", "palette": ["#0b1d22", "#7fe3cf", "#f1efe8"],
                   "display": "Fraunces", "body": "Inter", "fonts": "https://fonts.googleapis.com/css2?family=...", "note": "one line"}]}
The story board shows every beat's picture (or clip poster) with its line, in story order, and draws the phone crop
(the dashed frame) so you can check that the subject is inside it before building.
Needs playwright (pip install playwright && playwright install chromium).
"""
import argparse, html, json, subprocess, sys, tempfile
from pathlib import Path


def esc(s):
    return html.escape(str(s or ""))


def t(v):
    return next(iter(v.values()), "") if isinstance(v, dict) else (v or "")


def directions_html(j, base):
    fonts = "".join(f'<link rel="stylesheet" href="{esc(d["fonts"])}">' for d in j["directions"] if d.get("fonts"))
    cards = []
    for d in j["directions"]:
        chips = "".join(f'<i style="background:{esc(c)}"></i><small>{esc(c)}</small>' for c in d.get("palette", []))
        cards.append(f"""<div class="card"><img src="{(base / d['image']).resolve().as_uri()}">
<div class="meta"><h2 style="font-family:'{esc(d.get('display'))}',serif">{esc(d['name'])}</h2>
<p class="type" style="font-family:'{esc(d.get('body'))}',sans-serif">{esc(d.get('display'))} + {esc(d.get('body'))}. {esc(d.get('note'))}</p>
<div class="chips">{chips}</div></div></div>""")
    return fonts, "".join(cards), len(cards)


def crop_box(path, phone):
    """The 9:16 phone crop that build.py will cut, as CSS percentages over the picture."""
    if not phone or phone.get("image") or phone.get("crop") is False:
        return ""
    try:
        from PIL import Image
        w, h = Image.open(path).size
    except Exception:
        return ""
    cw = min(w, round(h * 9 / 16))
    x0 = max(0, min(w - cw, round(float(phone.get("focus", 0.5)) * w - cw / 2)))
    return f'<b class="crop" style="left:{x0 / w * 100:.1f}%;width:{cw / w * 100:.1f}%"></b>'


def story_html(s, base):
    assets = base / s.get("assets", "assets")
    clips = base / s.get("clips", "clips")
    cards = []
    for i, b in enumerate(s["beats"], 1):
        name = b.get("image") or (b.get("layers") or [None])[0] or (b.get("steps") and b["steps"][0].get("image"))
        src, box = None, ""
        if name:
            src = (assets / name).resolve().as_uri()
            if b.get("scene") != "steps":
                box = crop_box(assets / name, b.get("phone", {}))
        elif b.get("video"):
            v = clips / b["video"] if (clips / b["video"]).exists() else assets / b["video"]
            png = Path(tempfile.gettempdir()) / f"wf_poster_{i}.png"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1", "-i", str(v), "-frames:v", "1", str(png)], check=False)
            src = png.as_uri()
        tag = b.get("scene", "") + (" + clip" if b.get("video") else "") + (f" + {len(b['layers'])} layers" if b.get("layers") else "")
        cards.append(f"""<div class="card"><div class="pic"><img src="{src or ''}">{box}</div><div class="meta"><h2>{i}. {esc(t(b.get('title')))}</h2>
<p class="type">{esc(b.get('id'))} | {esc(tag)}</p></div></div>""")
    return "", "".join(cards), len(cards)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--directions")
    ap.add_argument("--story")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    src = Path(a.directions or a.story)
    j = json.loads(src.read_text(encoding="utf-8"))
    fonts, cards, n = directions_html(j, src.parent) if a.directions else story_html(j, src.parent)
    cols = 2 if n <= 4 else 3
    page = f"""<!doctype html><meta charset="utf-8">{fonts}<style>
body{{margin:0;background:#111;color:#eee;font:15px system-ui;padding:28px}}
.grid{{display:grid;grid-template-columns:repeat({cols},1fr);gap:22px}}
.card{{background:#1b1b1b;border-radius:14px;overflow:hidden}} img{{width:100%;aspect-ratio:16/9;object-fit:cover;display:block}}
.meta{{padding:14px 16px}} .pic{{position:relative;overflow:hidden}} .crop{{position:absolute;top:0;bottom:0;border:2px dashed #fff;box-shadow:0 0 0 9999px rgb(0 0 0 / .35)}} .card{{position:relative}} h2{{margin:0 0 6px;font-size:24px;font-weight:500}} .type{{margin:0 0 10px;color:#aaa}}
.chips{{display:flex;align-items:center;gap:6px;flex-wrap:wrap}} i{{width:26px;height:26px;border-radius:6px;display:inline-block;border:1px solid #333}} small{{color:#888;margin-inline-end:8px}}
</style><div class="grid">{cards}</div>"""
    tmp = Path(tempfile.gettempdir()) / "wf_board.html"
    tmp.write_text(page, encoding="utf-8")
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("pip install playwright && playwright install chromium")
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1600 if cols == 3 else 1400, "height": 300})
        pg.goto(tmp.as_uri(), wait_until="networkidle")
        pg.wait_for_timeout(500)
        pg.screenshot(path=a.out, full_page=True)
        b.close()
    print("BOARD", a.out)


if __name__ == "__main__":
    main()
