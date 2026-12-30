#!/usr/bin/env python3
"""
check.py - test the built scroll story the way visitors meet it, on three screens. Free and local.

  python scripts/check.py --site mystory/site --out mystory/check
  python scripts/check.py --site mystory/site --out mystory/check --lighthouse     # + Lighthouse on mobile (npx)
  python scripts/check.py --url https://<draft>--<site>.netlify.app --out mystory/check-live --screens none --lighthouse   # Lighthouse only

For each screen (390x844 phone with touch, 768x1024 tablet with touch, 1440x900 laptop):
  - one screenshot per beat, taken mid-beat after real scrolling   -> <out>/<screen>/NN_<beat>.png
  - a scroll recording from top to bottom (real scroll events)     -> <out>/scroll_<screen>.mp4
  - sideways overflow, layout shift while loading (CLS), console errors, missing files, images without width/height
Plus the phone with reduced motion turned on, and (with --lighthouse) Lighthouse mobile scores.
Writes <out>/report.json and prints a short summary. Feed the recordings to analyze.py for the review.

Preview locally: python scripts/check.py --site mystory/site --serve   (python -m http.server cannot seek video, so scrubbing breaks)

Needs: pip install playwright && playwright install chromium; ffmpeg; Node (npx) for Lighthouse.
"""
import argparse, functools, http.server, json, os, shutil, socketserver, subprocess, sys, threading
from pathlib import Path
import _env  # noqa: F401

SCREENS = {"phone": (390, 844, 3, True), "tablet": (768, 1024, 2, True), "laptop": (1440, 900, 1, False)}

CLS_JS = """() => { window.__cls = 0; window.__errs = window.__errs || [];
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; })
        .observe({type: 'layout-shift', buffered: true}); } catch (e) {} }"""

METRICS_JS = """() => {
  const se = document.scrollingElement;
  const imgs = [...document.images].filter(i => !i.getAttribute('width') || !i.getAttribute('height')).map(i => i.currentSrc || i.src);
  const wide = [...document.querySelectorAll('body *')].filter(e => { const r = e.getBoundingClientRect(); return r.right > innerWidth + 1 && getComputedStyle(e).position !== 'fixed'; })
     .slice(0, 5).map(e => e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.split(' ')[0] : ''));
  const bytes = performance.getEntriesByType('resource').reduce((a, r) => a + (r.transferSize || r.encodedBodySize || 0), 0);
  const over = se.scrollWidth > innerWidth + 1;
  return { overflowX: over, wideElements: over ? wide : [],
           imgsWithoutSize: imgs, pageHeight: se.scrollHeight, motion: document.documentElement.classList.contains('motion'),
           pins: document.querySelectorAll('.pin-spacer').length, transferKB: Math.round(bytes / 1024) };
}"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    """A local server with byte ranges: without them a browser cannot seek a video, so scroll-scrubbing would look broken."""
    def log_message(self, *a):
        pass

    def send_head(self):
        rng = self.headers.get("Range")
        path = self.translate_path(self.path)
        if not rng or not os.path.isfile(path):
            return super().send_head()
        size = os.path.getsize(path)
        a, _, b = rng.replace("bytes=", "").partition("-")
        start = int(a) if a else max(0, size - int(b))
        end = min(int(b), size - 1) if (a and b) else size - 1
        f = open(path, "rb")
        f.seek(start)
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        self._left = end - start + 1
        return f

    def copyfile(self, src, dst):
        left = getattr(self, "_left", None)
        if left is None:
            return super().copyfile(src, dst)
        while left > 0:
            chunk = src.read(min(65536, left))
            if not chunk:
                break
            dst.write(chunk)
            left -= len(chunk)


class Server(socketserver.ThreadingTCPServer):
    def handle_error(self, *a):   # a browser closing a video request early is normal
        pass


def serve(folder):
    handler = functools.partial(Quiet, directory=str(folder))
    httpd = Server(("127.0.0.1", 0), handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}/"


def beat_shots(pg, folder):
    folder.mkdir(parents=True, exist_ok=True)
    ids = pg.evaluate("() => [...document.querySelectorAll('.beat')].map(b => b.id)")
    shots = []
    for n, bid in enumerate(ids, 1):
        # a pinned scene near its end state (all text in), other beats in their middle
        y = pg.evaluate("""(id) => { const b = document.getElementById(id); const pin = b.querySelector('.pin-spacer'); const box = pin || b;
            const r = box.getBoundingClientRect(); return Math.max(0, scrollY + r.top + Math.max(0, (r.height - innerHeight) * (pin ? 0.88 : 0.5))); }""", bid)
        pg.evaluate("(y) => window.scrollTo(0, y)", y)
        pg.wait_for_timeout(900)
        f = folder / f"{n:02d}_{bid}.png"
        pg.screenshot(path=str(f))
        shots.append(str(f))
    return shots


def record_scroll(pg, seconds):
    h = pg.evaluate("() => document.scrollingElement.scrollHeight - innerHeight")
    steps = int(seconds * 30)
    pg.evaluate("() => window.scrollTo(0, 0)")
    pg.wait_for_timeout(600)
    for i in range(1, steps + 1):
        t = i / steps
        pg.evaluate("(y) => window.scrollTo(0, y)", h * t)   # plain scroll events, as a finger or wheel makes
        pg.wait_for_timeout(33)
    pg.wait_for_timeout(800)


def lighthouse(url, out):
    npx = shutil.which("npx")
    if not npx:
        return {"error": "npx not found (install Node 18+)"}
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            chrome = pw.chromium.executable_path
    except Exception:
        chrome = None
    env = dict(os.environ)
    if chrome:
        env["CHROME_PATH"] = chrome
    rep = Path(out) / "lighthouse-mobile.json"
    cmd = [npx, "-y", "lighthouse@12", url, "--quiet", "--output=json", f"--output-path={rep}",
           "--only-categories=performance,accessibility,best-practices,seo", "--chrome-flags=--headless=new --no-sandbox"]
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, shell=os.name == "nt", timeout=600)
    if not rep.exists():
        return {"error": (r.stderr or r.stdout)[-400:]}
    j = json.loads(rep.read_text(encoding="utf-8"))
    sc = {k: round((v.get("score") or 0) * 100) for k, v in j["categories"].items()}
    au = j["audits"]
    for k in ("largest-contentful-paint", "cumulative-layout-shift", "total-blocking-time", "first-contentful-paint", "speed-index"):
        if k in au:
            sc[k] = au[k].get("displayValue")
    sc["failing"] = [a["title"] for a in au.values() if a.get("score") is not None and a["score"] < 0.9
                     and a.get("scoreDisplayMode") in ("binary", "numeric", "metricSavings")][:12]
    return sc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", help="the built site folder (served locally)")
    ap.add_argument("--url", help="or a live URL")
    ap.add_argument("--out", default="check")
    ap.add_argument("--screens", default="phone,tablet,laptop")
    ap.add_argument("--seconds", type=float, default=14, help="length of each scroll recording")
    ap.add_argument("--lighthouse", action="store_true")
    ap.add_argument("--serve", action="store_true", help="only serve --site locally (with video seeking) until Ctrl+C")
    a = ap.parse_args()
    if a.serve and a.site:
        httpd, url = serve(Path(a.site).resolve())
        print(f"Serving {a.site} at {url}  (Ctrl+C to stop)", flush=True)
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            httpd.shutdown()
        return
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("pip install playwright  &&  playwright install chromium")
    if not (a.site or a.url):
        sys.exit("Give --site <folder> or --url <address>.")
    httpd = None
    url = a.url
    if a.site:
        httpd, url = serve(Path(a.site).resolve())
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    report = {"url": url, "screens": {}}

    screens = [x for x in a.screens.split(",") if x and x != "none"]
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--use-angle=default", "--enable-gpu", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
        for name in screens:
            w, h, dpr, touch = SCREENS[name]
            vid_dir = out / f"_rec_{name}"
            ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=dpr, is_mobile=touch, has_touch=touch,
                                 record_video_dir=str(vid_dir), record_video_size={"width": w, "height": h})
            pg = ctx.new_page()
            errs, missing = [], []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("response", lambda r: missing.append(f"{r.status} {r.url}") if r.status >= 400 else None)
            pg.add_init_script(f"({CLS_JS})()")
            pg.goto(url, wait_until="load")
            pg.wait_for_timeout(2500)
            if pg.evaluate("() => document.documentElement.classList.contains('motion')"):   # 3D engines: wait for the first frames
                try:
                    pg.wait_for_function("() => window.__ready === true", timeout=120000)
                    m_ready = pg.evaluate("() => performance.now()")
                    print(f"{name:7s} 3D ready after {m_ready / 1000:.1f} s", flush=True)
                except Exception:
                    errs.append("3D world did not become ready within 120 s")
            load_cls = pg.evaluate("() => +(window.__cls || 0).toFixed(4)")   # what Lighthouse calls CLS: shifts while loading
            record_scroll(pg, a.seconds)
            m = pg.evaluate(METRICS_JS)
            m["cls"] = load_cls
            shots = beat_shots(pg, out / name)
            m.update(consoleErrors=errs[:10], missing=missing[:10], screenshots=len(shots))
            video_path = pg.video.path() if pg.video else None
            ctx.close()
            if video_path and Path(video_path).exists():
                mp4 = out / f"scroll_{name}.mp4"
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video_path), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                                "-crf", "24", "-vf", "fps=30", "-movflags", "+faststart", str(mp4)], check=False)
                shutil.rmtree(vid_dir, ignore_errors=True)
                m["recording"] = str(mp4)
            report["screens"][name] = m
            flags = [k for k in ("overflowX",) if m[k]] + (["CLS %.3f" % m["cls"]] if m["cls"] > 0.1 else []) + \
                    (["console errors"] if errs else []) + (["missing files"] if missing else []) + (["images without size"] if m["imgsWithoutSize"] else [])
            print(f"{name:7s} {w}x{h}  pins {m['pins']}  CLS {m['cls']}  {m['transferKB']} KB loaded  {'PROBLEMS: ' + ', '.join(flags) if flags else 'clean'}")

        # reduced motion on a phone: every beat must still read as a finished still scene
        ctx = None if not screens else br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True, has_touch=True, reduced_motion="reduce")
        if ctx:
            pg = ctx.new_page()
            pg.goto(url, wait_until="load")
            pg.wait_for_timeout(1200)
            m = pg.evaluate(METRICS_JS)
            beat_shots(pg, out / "phone-reduced-motion")
            report["reduced_motion"] = {"motion_class": m["motion"], "pins": m["pins"], "overflowX": m["overflowX"]}
            print(f"reduced motion: {'OK (no pins, no scroll animation)' if not m['motion'] and not m['pins'] else 'PROBLEM: motion still on'}")
            ctx.close()
        br.close()

    if a.lighthouse:
        print("Lighthouse (mobile)...", flush=True)
        report["lighthouse_mobile"] = lighthouse(url, out)
        print("  " + json.dumps({k: v for k, v in report["lighthouse_mobile"].items() if k != "failing"}))
        if report["lighthouse_mobile"].get("failing"):
            print("  below 90: " + "; ".join(report["lighthouse_mobile"]["failing"]))
    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Screenshots, recordings and report.json in {out}")
    if httpd:
        httpd.shutdown()


if __name__ == "__main__":
    main()
