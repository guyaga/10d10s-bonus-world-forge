# Performance budget

This page covers the image engines (Depth Layers, Scrubbed Film, `build.py`). The 3D engines have their own budget, printed by
`build_world.py`: first view (HTML, CSS, runtime, first poster) under 450 KB; phone 3D files under 7 MB (splat 300-400k splats as SOG,
GLB under 2 MB with meshopt and WebP); desktop under 16 MB. Libraries for a splat story are about 1.5 MB over the wire (three.js + Spark),
loaded after the first paint. See `world-engines.md` and `pro-checklist.md`.

The story should feel instant on a mid-range phone on 4G. build.py prints every file against these numbers.

| What | Budget | How |
|---|---|---|
| First load (HTML + CSS + JS + first picture, phone) | <= 650 KB | CSS inlined, GSAP 3.13 + ScrollTrigger (~70 KB gzipped), story.js ~5 KB, hero AVIF |
| Hero picture on a phone (828 px) | <= 220 KB | AVIF quality 52, 9:16 crop, `fetchpriority="high"` + preload |
| Any other picture (828 px phone / 1600 px laptop) | <= 380 KB / 600 KB | AVIF + WebP, `srcset` + `sizes`, `loading="lazy"` |
| Desktop clip (720p, no sound) | <= 3 MB | H.264 CRF 26, keyframe every 8 frames for scrubbing, `faststart` |
| Phone clip (4:5 crop) | <= 1.8 MB | H.264 CRF 28 |
| Layout shift (CLS) | < 0.05 | every `img` has width and height; stages have fixed heights (`100svh`) |
| Lighthouse mobile | Performance >= 85, Accessibility >= 95, Best practices >= 95, SEO >= 90 | |

## What build.py does for you

- AVIF and WebP at 3 widths per picture, a separate phone crop, `<picture>` with `media` + `sizes`, width and height on every image.
- Preloads the first picture (phone and desktop versions with `media`), so the largest paint is the hero.
- Clips: desktop + phone files, a WebP poster each, `preload="none"`; story.js loads a clip only when it is one screen away and plays it only while it is on screen.
- File names carry a content hash, so Netlify can cache `/media/*` for a year (`_headers`) and a re-made picture still shows up at once.
- Deletes media files the pages no longer use.

## When something is over budget

1. A picture: lower its widths (`widths` in the beat code) or quality; check it is not a transparent layer that could be opaque.
2. A clip: shorten it (4 s is plenty for a scrub), or lower the CRF by 2 steps in build.py, or use `"desktop": "enter"` with a shorter loop.
3. Fonts: two families, two weights each. `display=swap`.
4. Lighthouse runs on the **Netlify draft** for real numbers (compression and HTTP/2); the local server in check.py has no compression, so local text sizes look worse.
