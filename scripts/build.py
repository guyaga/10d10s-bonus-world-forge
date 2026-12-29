#!/usr/bin/env python3
"""
build.py - turn story.json + the approved pictures and clips into a fast scroll-story site.

  python scripts/build.py --story mystory/story.json --out mystory/site
  python scripts/build.py --story mystory/story.json --out mystory/site --dir rtl   # layout check in right-to-left

What it does (free, local):
  - images  -> AVIF + WebP at several widths, plus a separate phone crop (9:16 by default) per beat
  - clips   -> H.264 MP4 without sound: a desktop file (short keyframe gap, so scroll-scrubbing is smooth),
               a phone file (4:5 crop) and a poster for each
  - writes index.html (+ one folder per extra language), story.js, the GSAP files and Netlify cache headers
  - prints the weight of every file against the performance budget (references/performance-budget.md)

Needs Pillow 11.3+ (AVIF) and ffmpeg. The story format is in references/scroll-techniques.md and examples/tidra/story.json.
"""
import argparse, hashlib, html, json, os, re, shutil, subprocess, sys, urllib.request
from pathlib import Path
import _env  # noqa: F401  (utf-8 console)

SKILL = Path(__file__).resolve().parent.parent
TPL = SKILL / "templates"
VENDOR = SKILL / "vendor"
GSAP_VER = "3.13.0"
GSAP_FILES = ["gsap.min.js", "ScrollTrigger.min.js"]
RTL_LANGS = {"he", "ar", "fa", "ur"}
LANG_NAMES = {"en": "English", "he": "עברית", "ar": "العربية", "fr": "Français", "es": "Español", "de": "Deutsch", "ru": "Русский"}
BUDGET = {"hero_phone": 220_000, "image": 380_000, "video_desktop": 3_000_000, "video_phone": 1_800_000, "first_load": 650_000}

try:
    from PIL import Image, features
except ImportError:
    sys.exit("Pillow is needed: pip install -r requirements.txt")
if not features.check("avif"):
    print("Note: this Pillow has no AVIF, so only WebP is written. pip install -U pillow  (11.3 or newer) adds AVIF.")
AVIF = features.check("avif")


def esc(s):
    return html.escape(s or "", quote=True)


class Builder:
    def __init__(self, story_path, out, force_dir=None):
        self.sp = Path(story_path).resolve()
        self.base = self.sp.parent
        self.s = json.loads(self.sp.read_text(encoding="utf-8"))
        self.out = Path(out).resolve()
        self.media = self.out / "media"
        self.media.mkdir(parents=True, exist_ok=True)
        self.assets = self.base / self.s.get("assets", "assets")
        self.clips = self.base / self.s.get("clips", "clips")
        self.force_dir = force_dir
        self.weights = []  # (label, file, bytes, budget)

    # ---------- helpers ----------
    def t(self, v, lang):
        if isinstance(v, dict):
            return v.get(lang) or next(iter(v.values()), "")
        return v or ""

    def src(self, name, where=None):
        p = (where or self.assets) / name
        if not p.exists():
            sys.exit(f"Missing file: {p}  (check the name in story.json)")
        return p

    def tag(self, p, extra=""):
        h = hashlib.sha1((str(p.stat().st_mtime_ns) + str(p.stat().st_size) + extra).encode()).hexdigest()[:8]
        return h

    def save(self, im, stem, w, fmt):
        f = self.media / f"{stem}-{w}.{fmt}"
        if not f.exists():
            im2 = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS) if im.width != w else im
            if fmt == "avif":
                im2.save(f, "AVIF", quality=52, speed=6)
            else:
                im2.save(f, "WEBP", quality=76, method=5)
        return f

    def variants(self, im, stem, widths):
        widths = sorted({min(w, im.width) for w in widths})
        res = {"webp": [], "avif": [], "w": im.width, "h": im.height}
        for w in widths:
            res["webp"].append((self.save(im, stem, w, "webp"), w))
            if AVIF:
                res["avif"].append((self.save(im, stem, w, "avif"), w))
        res["ratio"] = im.height / im.width
        return res

    def image(self, name, phone=None, phone_aspect=(9, 16), widths=(960, 1600, 2400), phone_widths=(540, 828, 1170)):
        """Returns desktop + phone variant sets for one picture."""
        p = self.src(name)
        im = Image.open(p)
        im = im.convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB")
        stem = re.sub(r"[^a-z0-9_-]", "-", p.stem.lower()) + "-" + self.tag(p)
        d = self.variants(im, stem, widths)
        ph = None
        phone = phone or {}
        if phone.get("image"):
            q = self.src(phone["image"])
            pim = Image.open(q)
            pim = pim.convert("RGBA") if pim.mode in ("RGBA", "LA", "P") else pim.convert("RGB")
            ph = self.variants(pim, re.sub(r"[^a-z0-9_-]", "-", q.stem.lower()) + "-" + self.tag(q), phone_widths)
        elif phone_aspect and phone.get("crop", True):
            aw, ah = phone_aspect
            cw = min(im.width, round(im.height * aw / ah))
            ch = min(im.height, round(cw * ah / aw))
            fx, fy = float(phone.get("focus", 0.5)), float(phone.get("focus_y", 0.5))
            x0 = max(0, min(im.width - cw, round(fx * im.width - cw / 2)))
            y0 = max(0, min(im.height - ch, round(fy * im.height - ch / 2)))
            crop = im.crop((x0, y0, x0 + cw, y0 + ch))
            ph = self.variants(crop, f"{stem}-p{aw}x{ah}-{int(fx * 100)}", phone_widths)
        return {"d": d, "p": ph}

    def rel(self, f, depth):
        return ("../" * depth) + "media/" + f.name

    def srcset(self, lst, depth):
        return ", ".join(f"{self.rel(f, depth)} {w}w" for f, w in lst)

    def picture(self, v, alt, depth, sizes="100vw", eager=False, cls="", focus=None):
        d, p = v["d"], v["p"]
        out = ["<picture>"]
        if p:
            pw, phh = p["webp"][-1][1], round(p["webp"][-1][1] * p["ratio"])
            if p["avif"]:
                out.append(f'<source media="(max-width: 767px)" type="image/avif" srcset="{self.srcset(p["avif"], depth)}" sizes="100vw" width="{pw}" height="{phh}">')
            out.append(f'<source media="(max-width: 767px)" type="image/webp" srcset="{self.srcset(p["webp"], depth)}" sizes="100vw" width="{pw}" height="{phh}">')
        if d["avif"]:
            out.append(f'<source type="image/avif" srcset="{self.srcset(d["avif"], depth)}" sizes="{sizes}">')
        out.append(f'<source type="image/webp" srcset="{self.srcset(d["webp"], depth)}" sizes="{sizes}">')
        mid = d["webp"][min(1, len(d["webp"]) - 1)]
        load = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
        pos = f' style="--fx:{round(float(focus) * 100)}%"' if focus is not None else ""
        out.append(f'<img src="{self.rel(mid[0], depth)}" width="{mid[1]}" height="{round(mid[1] * d["ratio"])}" alt="{esc(alt)}" {load} decoding="async"{pos}{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}>')
        out.append("</picture>")
        return "".join(out)

    def ff(self, args):
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], capture_output=True, text=True)
        if r.returncode:
            sys.exit("ffmpeg failed: " + r.stderr[-400:])

    def video(self, name, focus=0.5, phone_aspect=(4, 5)):
        p = self.src(name, self.clips if (self.clips / name).exists() else self.assets)
        stem = re.sub(r"[^a-z0-9_-]", "-", p.stem.lower()) + "-" + self.tag(p, str(focus))
        dv, pv = self.media / f"{stem}-d.mp4", self.media / f"{stem}-p.mp4"
        common = ["-an", "-c:v", "libx264", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
        if not dv.exists():
            self.ff(["-i", str(p), "-vf", "scale='min(1280,iw)':-2", "-crf", "26", "-g", "8", "-keyint_min", "8", *common, str(dv)])
        aw, ah = phone_aspect
        crop = f"crop='min(iw,ih*{aw}/{ah})':ih:'max(0,min(iw-ih*{aw}/{ah},iw*{focus}-ih*{aw}/{ah}/2))':0,scale='min(720,iw)':-2"
        if not pv.exists():
            self.ff(["-i", str(p), "-vf", crop, "-crf", "28", "-g", "24", *common, str(pv)])
        posters = {}
        for key, f in (("d", dv), ("p", pv)):
            png = self.media / f"{f.stem}-poster.png"
            web = self.media / f"{f.stem}-poster.webp"
            if not web.exists():
                self.ff(["-i", str(f), "-frames:v", "1", str(png)])
                Image.open(png).save(web, "WEBP", quality=72, method=5)
                png.unlink()
            posters[key] = web
        return {"d": dv, "p": pv, "pd": posters["d"], "pp": posters["p"]}

    # ---------- scenes ----------
    def copy_block(self, b, lang, h="h2", extra=""):
        parts = []
        if b.get("kicker"):
            parts.append(f'<p class="kicker">{esc(self.t(b["kicker"], lang))}</p>')
        if b.get("title"):
            parts.append(f"<{h}>{esc(self.t(b['title'], lang))}</{h}>")
        if b.get("lines"):
            lines = self.t(b["lines"], lang) if isinstance(b["lines"], dict) else b["lines"]
            parts.append('<div class="lines">' + "".join(f"<p>{esc(self.t(l, lang))}</p>" for l in lines) + "</div>")
        if b.get("text"):
            parts.append(f"<p>{esc(self.t(b['text'], lang))}</p>")
        return f'<div class="copy">{"".join(parts)}{extra}</div>'

    def beat(self, b, i, lang, depth):
        scene = b.get("scene", "hero")
        bid = esc(b.get("id", f"beat{i + 1}"))
        place = b.get("place", "start")
        phone = b.get("phone", {})
        places = " ".join("place-" + x for x in place.split()) + (f" phone-{phone['place']}" if phone.get("place") else "")
        alt = self.t(b.get("alt", ""), lang)
        focus = b.get("focus", phone.get("focus"))   # where the subject is (0 left .. 1 right): used for crops on tall screens
        attrs = f'class="beat beat--{scene} {places}" id="{bid}" data-scene="{scene}"'
        if scene in ("hero", "reveal", "close"):
            v = self.image(b["image"], phone)
            self.weigh(v, "hero_phone" if i == 0 else "image", b["image"])
            extra = ""
            if scene == "hero" and self.ui(lang, "cue"):
                extra = f'<span class="cue" aria-hidden="true">{esc(self.ui(lang, "cue"))}</span>'
            if scene == "close" and self.s.get("cta"):
                c = self.s["cta"]
                extra = f'<p><a class="btn" href="{esc(c.get("href", "#"))}">{esc(self.t(c.get("label"), lang))}</a></p>'
            h = "h1" if i == 0 else "h2"
            return (f'<section {attrs}><div class="stage"><div class="media">{self.picture(v, alt, depth, eager=(i == 0), focus=focus)}</div>'
                    f'<div class="scrim"></div>{self.copy_block(b, lang, h, extra)}</div></section>')
        if scene == "layers":
            pics = []
            for n, name in enumerate(b["layers"]):
                v = self.image(name, phone)
                self.weigh(v, "image", name)
                pics.append(f'<div class="layer">{self.picture(v, alt if n == 0 else "", depth, eager=(i == 0 and n == 0), focus=focus)}</div>')
            dep = ",".join(str(x) for x in b.get("depth", []))
            return (f'<section {attrs} data-depth="{dep}"><div class="stage">{"".join(pics)}'
                    f'<div class="scrim"></div>{self.copy_block(b, lang)}</div></section>')
        if scene == "video":
            v = self.video(b["video"], float(phone.get("focus", 0.5)))
            for k, lab in (("d", "video_desktop"), ("p", "video_phone")):
                self.weights.append((f"{b['video']} {'desktop' if k == 'd' else 'phone'} clip", v[k].name, v[k].stat().st_size, BUDGET[lab]))
            mode = b.get("desktop", "scrub")
            loop = " loop" if b.get("loop", True) else ""
            pos = f' style="--fx:{round(float(focus) * 100)}%"' if focus is not None else ""
            vid = (f'<video muted playsinline{loop} preload="none"{pos} poster="{self.rel(v["pd"], depth)}" aria-label="{esc(alt)}" '
                   f'data-d="{self.rel(v["d"], depth)}" data-m="{self.rel(v["p"], depth)}" '
                   f'data-pd="{self.rel(v["pd"], depth)}" data-pm="{self.rel(v["pp"], depth)}"></video>')
            return (f'<section {attrs} data-desktop="{mode}"><div class="stage"><div class="media">{vid}</div>'
                    f'<div class="scrim"></div>{self.copy_block(b, lang)}</div></section>')
        if scene == "steps":
            imgs = [s.get("image") for s in b["steps"] if s.get("image")] or [b["image"]]
            pics = []
            for n, name in enumerate(imgs):
                v = self.image(name, phone, phone_aspect=None, widths=(640, 828, 1200, 1600))
                self.weigh(v, "image", name)
                pics.append(self.picture(v, alt if n == 0 else "", depth, sizes="(max-width: 767px) 100vw, 50vw"))
            steps = "".join(f'<div class="step"><h3>{esc(self.t(s.get("title"), lang))}</h3><p>{esc(self.t(s.get("text"), lang))}</p></div>' for s in b["steps"])
            head = ""
            if b.get("title"):
                head = f'<div class="head"><h2>{esc(self.t(b["title"], lang))}</h2>' + (f'<p>{esc(self.t(b.get("text"), lang))}</p>' if b.get("text") else "") + "</div>"
            order = ' style="--pic-order:1"' if "end" in place.split() else ""
            phone_head = head.replace('class="head"', 'class="steps-head"') if head else ""
            return f'<section {attrs}>{phone_head}<div class="steps"{order}><div class="pic">{"".join(pics)}</div><div class="list">{head}{steps}</div></div></section>'
        sys.exit(f"Unknown scene '{scene}' in beat {bid}. Use hero, layers, video, reveal, steps or close.")

    def weigh(self, v, budget_key, name):
        """Record the file a typical phone (828 px) and laptop (1600 px) would download."""
        for key, want, budget in (("p", 828, BUDGET[budget_key]), ("d", 1600, BUDGET["image"] * 1.6)):
            if v.get(key):
                lst = v[key]["avif"] or v[key]["webp"]
                f, w = min(lst, key=lambda fw: abs(fw[1] - want))
                self.weights.append((f"{name} {'phone' if key == 'p' else 'desktop'} {w}w", f.name, f.stat().st_size, budget))

    def ui(self, lang, key):
        v = (self.s.get("ui") or {}).get(key, {"cue": {"en": "Scroll"}, "skip": {"en": "Skip to the story"}}.get(key, ""))
        if isinstance(v, dict):
            return v.get(lang) or (v.get("en", "") if key == "skip" else "")
        return v

    # ---------- page ----------
    def theme_css(self, rtl):
        th = self.s.get("theme", {})
        bg = th.get("bg", "#0b0f10")
        r, g, b = (int(bg.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
        acc = th.get("accent", "#f2c14e")
        ar, ag, ab = (int(acc.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
        on = "#0b0b0b" if (0.299 * ar + 0.587 * ag + 0.114 * ab) > 150 else "#ffffff"
        disp = th.get("display_rtl" if rtl else "display", th.get("display", "Georgia"))
        body = th.get("body_rtl" if rtl else "body", th.get("body", "system-ui"))
        return (f":root{{--bg:{bg};--bg-rgb:{r} {g} {b};--ink:{th.get('ink', '#f3f1ec')};--soft:{th.get('soft', '#a9b0ad')};"
                f"--accent:{acc};--on-accent:{th.get('on_accent', on)};--display:'{disp}',Georgia,serif;--body:'{body}',system-ui,sans-serif;"
                f"--display-weight:{th.get('display_weight', 500)};--start:{'right' if rtl else 'left'}}}"
                + (th.get("css", "") or ""))

    def favicon(self):
        b = self.s.get("brand", {})
        if b.get("favicon"):
            p = self.src(b["favicon"], self.base)
            shutil.copy(p, self.out / p.name)
            return "/" + p.name
        acc = self.s.get("theme", {}).get("accent", "#f2c14e").replace("#", "%23")
        return f"data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><circle cx='16' cy='16' r='12' fill='{acc}'/></svg>"

    def vendor(self):
        VENDOR.mkdir(exist_ok=True)
        ok = True
        for f in GSAP_FILES:
            p = VENDOR / f"{GSAP_VER}-{f}"
            if not p.exists():
                try:
                    urllib.request.urlretrieve(f"https://cdn.jsdelivr.net/npm/gsap@{GSAP_VER}/dist/{f}", p)
                except Exception:
                    ok = False
        if ok:
            (self.out / "js").mkdir(exist_ok=True)
            for f in GSAP_FILES:
                shutil.copy(VENDOR / f"{GSAP_VER}-{f}", self.out / "js" / f)
        return ok

    def page(self, lang, depth, langs, local_gsap):
        rtl = (self.force_dir == "rtl") or (self.force_dir is None and lang in RTL_LANGS)
        s = self.s
        beats = "".join(self.beat(b, i, lang, depth) for i, b in enumerate(s["beats"]))
        first = s["beats"][0]
        th = s.get("theme", {})
        fonts = th.get("fonts_rtl" if rtl else "fonts") or th.get("fonts")
        font_links = ""
        if fonts:
            # fonts load without blocking the first paint (display=swap in the URL keeps text visible)
            font_links = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
                          f'<link rel="preload" as="style" href="{esc(fonts)}" onload="this.onload=null;this.rel=\'stylesheet\'">'
                          f'<noscript><link rel="stylesheet" href="{esc(fonts)}"></noscript>')
        # preload the first picture (phone + desktop) so the first paint is fast
        pre = ""
        if first.get("scene") in ("hero", "reveal", "close", "layers"):
            name = first.get("image") or first["layers"][0]
            v = self.image(name, first.get("phone", {}))
            kind = "avif" if v["d"]["avif"] else "webp"
            if v["p"]:
                pre += f'<link rel="preload" as="image" type="image/{kind}" media="(max-width: 767px)" imagesrcset="{self.srcset(v["p"][kind], depth)}" imagesizes="100vw" fetchpriority="high">'
            pre += f'<link rel="preload" as="image" type="image/{kind}" media="(min-width: 768px)" imagesrcset="{self.srcset(v["d"][kind], depth)}" imagesizes="100vw" fetchpriority="high">'
            og = self.rel(v["d"]["webp"][min(1, len(v["d"]["webp"]) - 1)][0], depth)
        else:
            og = ""
        others = [l for l in langs if l != lang]
        lang_link = ""
        if others:
            o = others[0]
            href = ("../" * depth) + ("" if o == langs[0] else f"{o}/")
            lang_link = f'<a class="lang" href="{href or "./"}" hreflang="{o}" lang="{o}">{esc(LANG_NAMES.get(o, o))}</a>'
        cta = s.get("cta")
        top_cta = f'<a class="btn" href="{esc(cta.get("href", "#"))}">{esc(self.t(cta.get("short", cta.get("label")), lang))}</a>' if cta else ""
        brand = s.get("brand", {})
        mark = esc(brand.get("name", ""))
        if brand.get("logo"):
            lp = self.src(brand["logo"], self.base)
            shutil.copy(lp, self.media / lp.name)
            mark = f'<img src="{self.rel(self.media / lp.name, depth)}" alt="{esc(brand.get("name", ""))}" width="120" height="28">'
        js = "".join(f'<script defer src="{("../" * depth)}js/{f}"></script>' for f in GSAP_FILES) if local_gsap else \
            "".join(f'<script defer src="https://cdn.jsdelivr.net/npm/gsap@{GSAP_VER}/dist/{f}"></script>' for f in GSAP_FILES)
        css = (TPL / "story.css").read_text(encoding="utf-8")
        if s.get("css"):
            css += "\n" + (self.base / s["css"]).read_text(encoding="utf-8")
        title = esc(self.t(s.get("title", brand.get("name", "")), lang))
        desc = esc(self.t(s.get("description", ""), lang))
        foot = esc(self.t(s.get("footer", ""), lang))
        return f"""<!doctype html>
<html lang="{lang}" dir="{'rtl' if rtl else 'ltr'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="{esc(th.get('bg', '#0b0f10'))}">
<link rel="icon" href="{self.favicon()}">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">{f'<meta property="og:image" content="{og}">' if og else ''}
<meta name="twitter:card" content="summary_large_image">
{pre}{font_links}
<style>{self.theme_css(rtl)}{css}</style>
{js}<script defer src="{('../' * depth)}story.js"></script>
</head>
<body id="top">
<a class="skip" href="#{esc(s['beats'][1].get('id', 'beat2')) if len(s['beats']) > 1 else 'top'}">{esc(self.ui(lang, 'skip'))}</a>
<header class="top"><a class="mark" href="#top">{mark}</a>{lang_link}{top_cta}</header>
<div class="bar" aria-hidden="true"></div>
<main>{beats}</main>
<footer class="foot"><span>{foot}</span><span>{mark if not brand.get('logo') else esc(brand.get('name', ''))}</span></footer>
</body>
</html>
"""

    def run(self):
        langs = self.s.get("langs") or [self.s.get("lang", "en")]
        local = self.vendor()
        shutil.copy(self.base / self.s["js"] if self.s.get("js") else TPL / "story.js", self.out / "story.js")
        for n, lang in enumerate(langs):
            d = self.out if n == 0 else self.out / lang
            d.mkdir(parents=True, exist_ok=True)
            (d / "index.html").write_text(self.page(lang, 0 if n == 0 else 1, langs, local), encoding="utf-8")
        (self.out / "_headers").write_text("/media/*\n  Cache-Control: public, max-age=31536000, immutable\n/js/*\n  Cache-Control: public, max-age=31536000, immutable\n", encoding="utf-8")
        # drop media files that the pages no longer use
        pages = "".join(p.read_text(encoding="utf-8") for p in self.out.rglob("index.html"))
        for f in self.media.iterdir():
            if f.name not in pages:
                f.unlink()
        self.report(local)

    def report(self, local):
        print(f"Built {self.out / 'index.html'}  (GSAP {'self-hosted' if local else 'from jsDelivr'})")
        seen, over = set(), 0
        for lab, name, size, budget in self.weights:
            if name in seen:
                continue
            seen.add(name)
            flag = "OVER" if size > budget else "ok  "
            over += size > budget
            print(f"  {flag} {size / 1000:7.0f} KB  (budget {budget / 1000:.0f})  {lab}")
        total = sum(f.stat().st_size for f in self.out.rglob("*") if f.is_file())
        print(f"Site folder: {total / 1e6:.1f} MB in all. {'Everything is inside the budget.' if not over else f'{over} file(s) over budget: see references/performance-budget.md'}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--story", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dir", choices=["ltr", "rtl"], help="force a direction (to check the mirrored layout)")
    a = ap.parse_args()
    if not shutil.which("ffmpeg"):
        print("Note: ffmpeg is not on PATH; video beats will fail. Install it (Windows: winget install Gyan.FFmpeg).")
    Builder(a.story, a.out, a.dir).run()


if __name__ == "__main__":
    main()
