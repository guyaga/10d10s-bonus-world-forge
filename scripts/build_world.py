#!/usr/bin/env python3
"""
build_world.py - build a 3D scroll story (engines: splat, orbit, field) from story.json. Free and local.

  python scripts/build_world.py --story <name>/story.json --out <name>/site
  python scripts/build_world.py --story <name>/story.json --out <name>/site --brand ~/.claude/brand-kits/<brand>/brand.json

What it does:
  - copies the runtime (templates/world), the libraries (three.js r180, Spark 2.5, GSAP 3.15 + ScrollTrigger, Lenis;
    downloaded once into the skill's vendor/ folder), the world/model files and the beat posters into <out>/
  - writes index.html: every beat is a real HTML section (words readable without JavaScript), the story data inline,
    the first poster as the first paint, an import map, fonts, Open Graph tags
  - prints the loading budget: first view (what shows before the 3D) and the 3D payload per device class

The story.json format is in references/world-engines.md. For the layered 2.5D and scrubbed-film engines use build.py.
"""
import argparse, html, json, re, shutil, sys, urllib.request
from pathlib import Path
import _env  # noqa: F401

SKILL = Path(__file__).resolve().parent.parent
VENDOR = SKILL / "vendor" / "world"
J = "https://cdn.jsdelivr.net/npm/"
LIBS = {
    "three/build/three.module.js": J + "three@0.180.0/build/three.module.js",
    "three/build/three.core.js": J + "three@0.180.0/build/three.core.js",
    "three/addons/loaders/GLTFLoader.js": J + "three@0.180.0/examples/jsm/loaders/GLTFLoader.js",
    "three/addons/utils/BufferGeometryUtils.js": J + "three@0.180.0/examples/jsm/utils/BufferGeometryUtils.js",
    "three/addons/libs/meshopt_decoder.module.js": J + "three@0.180.0/examples/jsm/libs/meshopt_decoder.module.js",
    "three/addons/environments/RoomEnvironment.js": J + "three@0.180.0/examples/jsm/environments/RoomEnvironment.js",
    "three/addons/postprocessing/Pass.js": J + "three@0.180.0/examples/jsm/postprocessing/Pass.js",
    "spark/spark.module.js": J + "@sparkjsdev/spark@2.5.0/dist/spark.module.js",
    "gsap/gsap.min.js": J + "gsap@3.15.1/dist/gsap.min.js",
    "gsap/ScrollTrigger.min.js": J + "gsap@3.15.1/dist/ScrollTrigger.min.js",
    "lenis/lenis.min.js": J + "lenis@1.3.32/dist/lenis.min.js",
}
BUDGET = {"first_view_kb": 450, "phone_3d_mb": 7, "desktop_3d_mb": 16}


def vendor():
    for rel, url in LIBS.items():
        f = VENDOR / rel
        if f.exists() and f.stat().st_size > 1000:
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        print(f"  downloading {rel} (once)")
        with urllib.request.urlopen(url, timeout=120) as r:
            f.write_bytes(r.read())


def words(text):
    """Split a title into word spans for the reveal. *text* becomes an accented italic."""
    out = []
    for em, plain in re.findall(r"\*([^*]+)\*|([^*]+)", text):
        chunk = em or plain
        for w in chunk.split():
            inner = html.escape(w)
            if em:
                inner = f"<em>{inner}</em>"
            out.append(f'<span class="w" style="--i:{len(out)}"><span>{inner}</span></span>')
    return " ".join(out)


def brand_from_kit(path):
    b = json.loads(Path(path).expanduser().read_text(encoding="utf-8"))
    c, t = b.get("colors", {}), b.get("typography", {})
    return {"name": b.get("display_name") or b.get("name"), "bg": c.get("primary"), "ink": c.get("text"), "accent": c.get("accent"),
            "bg2": c.get("secondary"), "fontDisplay": t.get("headline"), "fontBody": t.get("body"), "fontMono": t.get("mono")}


def picture(story_dir, n, out, cls=""):
    """<picture> for beat n's posters (phone portrait + desktop), if posters.py made them."""
    pdir = story_dir / "posters"
    desk, phone = pdir / f"{n:02d}-desk.webp", pdir / f"{n:02d}-phone.webp"
    if not desk.exists():
        return ""
    (out / "posters").mkdir(parents=True, exist_ok=True)
    shutil.copy(desk, out / "posters" / desk.name)
    src_phone = ""
    if phone.exists():
        shutil.copy(phone, out / "posters" / phone.name)
        src_phone = f'<source media="(max-width: 760px)" srcset="posters/{phone.name}" width="780" height="1688">'
    load = 'fetchpriority="high"' if n == 0 else 'loading="lazy"'
    return f'<picture{cls}>{src_phone}<img src="posters/{desk.name}" alt="" width="1600" height="1000" {load} decoding="async"></picture>'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--story", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--brand", help="a brand-kit brand.json: its colours and fonts override story.json's")
    a = ap.parse_args()
    sp = Path(a.story).resolve()
    S = json.loads(sp.read_text(encoding="utf-8"))
    story_dir = sp.parent
    out = Path(a.out).resolve()
    if S.get("engine") not in ("splat", "orbit", "field"):
        sys.exit("story.json 'engine' must be splat, orbit or field (layers and film: use build.py).")
    if a.brand:
        S["brand"].update({k: v for k, v in brand_from_kit(a.brand).items() if v})
    B = S["brand"]
    beats = S["beats"]
    for i, b in enumerate(beats):
        if "cam" not in b:
            sys.exit(f"beat {i + 1} has no cam (pos and look). See references/world-engines.md.")

    print("Libraries")
    vendor()
    if out.exists():
        for sub in ("vendor", "assets", "posters"):
            shutil.rmtree(out / sub, ignore_errors=True)
    out.mkdir(parents=True, exist_ok=True)
    need = [k for k in LIBS if not (k.startswith("spark/") and S["engine"] != "splat")]
    for rel in need:
        (out / "vendor" / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(VENDOR / rel, out / "vendor" / rel)
    for f in ("world.js", "world.css"):
        shutil.copy(SKILL / "templates" / "world" / f, out / f)
    if S.get("css"):
        shutil.copy(story_dir / S["css"], out / "story.css")

    # assets the 3D needs
    payload = {"phone": 0, "desktop": 0}
    def take(rel):
        src = story_dir / rel
        if not src.exists():
            sys.exit(f"Missing file: {src}")
        dst = out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, dst)
        return src.stat().st_size
    if S["engine"] == "splat":
        payload["desktop"] += take(S["world"]["desktop"])
        payload["phone"] += take(S["world"]["phone"]) if S["world"].get("phone") else payload["desktop"]
    if S.get("product", {}).get("glb"):
        n = take(S["product"]["glb"])
        payload["desktop"] += n
        payload["phone"] += n
    for extra in S.get("assets", []):
        take(extra)

    # html
    rail = "".join(f'<li><span>{html.escape(b.get("rail") or b.get("kicker") or str(i + 1))}</span></li>' for i, b in enumerate(beats))
    secs = []
    callouts = []
    for i, b in enumerate(beats):
        tag = "h1" if i == 0 else "h2"
        parts = []
        if b.get("kicker"):
            parts.append(f'<p class="kicker">{html.escape(b["kicker"])}</p>')
        if b.get("title"):
            parts.append(f"<{tag}{' class=\"hero\"' if i == 0 else ''}>{words(b['title'])}</{tag}>")
        if b.get("body"):
            parts.append(f'<p class="body">{html.escape(b["body"])}</p>')
        if b.get("facts"):
            parts.append('<ul class="facts">' + "".join(f"<li><b>{html.escape(v)}</b>{html.escape(l)}</li>" for v, l in b["facts"]) + "</ul>")
        if i == len(beats) - 1 and S.get("cta"):
            c = S["cta"]
            parts.append(f'<a class="cta" href="{html.escape(c.get("href", "#"))}">{html.escape(c["label"])}</a>')
            if c.get("fine"):
                parts.append(f'<p class="fine">{html.escape(c["fine"])}</p>')
        for co in b.get("callouts", []):
            callouts.append(f'<div class="callout" data-beat="{i}" data-at="{json.dumps(co["at"])}"><span>{html.escape(co["label"])}</span></div>')
        side = f' data-side="{b["side"]}"' if b.get("side") else ""
        h = f' style="--beat-h:{b["height"]}"' if b.get("height") else ""
        secs.append(f'<section class="beat" id="{html.escape(b.get("id", f"b{i + 1}"))}"{side}{h}>{picture(story_dir, i, out)}'
                    f'<div class="copy">{"".join(parts)}</div></section>')

    fonts = [B.get("fontDisplay", "Instrument Serif"), B.get("fontBody", "Geist"), B.get("fontMono", "Geist Mono")]
    fam = "&".join("family=" + f.replace(" ", "+") + (":ital,wght@0,400;1,400" if k == 0 else ":wght@400;500;600") for k, f in enumerate(dict.fromkeys(fonts)))
    lang, d = S.get("lang", "en"), S.get("dir", "ltr")
    title = html.escape(S.get("title", B.get("name", "Story")))
    desc = html.escape(S.get("description", ""))
    og = '<meta property="og:image" content="posters/00-desk.webp">' if (story_dir / "posters" / "00-desk.webp").exists() else ""
    stage_pic = picture(story_dir, 0, out)
    imports = {"three": "./vendor/three/build/three.module.js", "three/addons/": "./vendor/three/addons/"}
    if S["engine"] == "splat":
        imports["@sparkjsdev/spark"] = "./vendor/spark/spark.module.js"
    data = json.dumps({k: v for k, v in S.items() if k not in ("notes",)}, ensure_ascii=False).replace("</", "<\\/")
    doc = f"""<!doctype html>
<html lang="{lang}" dir="{d}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">{og}
<meta name="theme-color" content="{B['bg']}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Ccircle cx='32' cy='32' r='30' fill='{B['accent'].replace('#', '%23')}'/%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{fam}&display=swap">
<link rel="stylesheet" href="world.css">{'<link rel="stylesheet" href="story.css">' if S.get("css") else ""}
<style>:root{{--bg:{B['bg']};--bg2:{B.get('bg2', B['bg'])};--ink:{B['ink']};--accent:{B['accent']};
--font-display:"{fonts[0]}",Georgia,serif;--font-body:"{fonts[1]}",system-ui,sans-serif;--font-mono:"{fonts[2]}",ui-monospace,monospace}}</style>
<script type="importmap">{json.dumps({"imports": imports})}</script>
<script>if(matchMedia('(prefers-reduced-motion: reduce)').matches&&!location.search.includes('poster'))document.documentElement.classList.add('still')</script>
</head>
<body>
<a class="sr" href="#{html.escape(beats[-1].get('id', f'b{len(beats)}'))}">Skip to the end</a>
<div class="stage" aria-hidden="true">{stage_pic}<canvas id="gl"></canvas></div>
<div class="grain" aria-hidden="true"></div>
<div class="load" aria-hidden="true"><i></i></div>
<header class="top"><a class="mark" href="#">{html.escape(B.get('name', ''))}</a>{f'<a class="go" href="{html.escape(S["cta"].get("href", "#"))}">{html.escape(S["cta"].get("short", S["cta"]["label"]))}</a>' if S.get("cta") else ""}</header>
<ol class="rail" aria-hidden="true"><b></b>{rail}</ol>
<div class="callouts" aria-hidden="true">{"".join(callouts)}</div>
<main>
{chr(10).join(secs)}
</main>
<script id="story-data" type="application/json">{data}</script>
<script src="vendor/gsap/gsap.min.js" defer></script>
<script src="vendor/gsap/ScrollTrigger.min.js" defer></script>
<script src="vendor/lenis/lenis.min.js" defer></script>
<script>addEventListener('load',()=>{{const go=()=>{{const s=document.createElement('script');s.type='module';s.src='world.js';document.body.append(s)}};(window.requestIdleCallback||setTimeout)(go,{{timeout:1200}})}})</script>
</body>
</html>
"""
    (out / "index.html").write_text(doc, encoding="utf-8")
    # netlify: long cache for heavy files, right type for splats
    (out / "_headers").write_text("/assets/*\n  Cache-Control: public, max-age=31536000, immutable\n/vendor/*\n  Cache-Control: public, max-age=31536000, immutable\n"
                                  "/*.sog\n  Content-Type: application/octet-stream\n", encoding="utf-8")

    # budget
    first = (out / "index.html").stat().st_size + (out / "world.css").stat().st_size + (out / "world.js").stat().st_size
    p0 = out / "posters" / "00-phone.webp"
    d0 = out / "posters" / "00-desk.webp"
    libs = sum((out / "vendor" / r).stat().st_size for r in need)
    print(f"\nBuilt {out / 'index.html'}  ({len(beats)} beats, engine {S['engine']})")
    fv_phone = (first + (p0.stat().st_size if p0.exists() else 0)) / 1024
    fv_desk = (first + (d0.stat().st_size if d0.exists() else 0)) / 1024
    print(f"First view (before any 3D): phone {fv_phone:.0f} KB, desktop {fv_desk:.0f} KB  (budget {BUDGET['first_view_kb']} KB)"
          + ("" if max(fv_phone, fv_desk) <= BUDGET["first_view_kb"] else "  OVER"))
    print(f"3D payload: libraries {libs / 1e6:.1f} MB raw (about a third over the wire, gzip), "
          f"phone files {payload['phone'] / 1e6:.1f} MB (budget {BUDGET['phone_3d_mb']}), desktop files {payload['desktop'] / 1e6:.1f} MB (budget {BUDGET['desktop_3d_mb']})")
    if payload["phone"] / 1e6 > BUDGET["phone_3d_mb"]:
        print("  OVER on phones: make a lighter phone world (scripts/splat_web.py --phone 300000) or a smaller GLB.")
    if not d0.exists():
        print("No posters yet: run scripts/posters.py --site <out> --story <story.json>, then build again (first paint, reduced motion, no-WebGL).")


if __name__ == "__main__":
    main()
