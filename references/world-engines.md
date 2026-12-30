# World engines

Five ways to tell a story by scrolling. Pick one per story (step 3 of SKILL.md). The first three are real 3D (WebGL);
the last two are the image-and-video engines from `build.py`.

| # | Engine | The visitor feels | Best for | Assets it needs | Cost (Dec 2026) | Build |
|---|---|---|---|---|---|---|
| 1 | **Splat Flight** | walking through a real place | products with a place (a workshop, a greenhouse, a studio, a shop), venues, services that happen somewhere | one Gaussian-splat world (+ optional product GLB) | $0.50 world (fal Mundus Dev) or free from a phone scan; +$0.30 GLB | `build_world.py` |
| 2 | **Product Orbit** | holding the product, turning it in the light | physical products: bottles, gadgets, shoes, furniture, packaging | one GLB of the product | $0.30 (Trellis 2) / $0.90 (Hunyuan3D v3 PBR) or the member's own CAD/GLB | `build_world.py` |
| 3 | **Particle Field** | an idea forming out of nothing | ideas, software, services without a physical object, AI and data stories | nothing (optionally a GLB or logo to form) | free | `build_world.py` |
| 4 | **Depth Layers** (2.5D) | stepping into a painting | illustrated worlds, stories with characters, anything that starts as pictures | 5-8 pictures, one layer split | about $0.30 | `build.py` |
| 5 | **Scrubbed Film** | directing a film with your thumb | a change of state (off to on, raw to finished), a process | 1-3 short clips (first and last frame) | $0.35-1.40 per clip | `build.py` |

**Opinionated default:** Splat Flight when the thing lives in a place, Product Orbit when it is an object you could hold,
Particle Field when there is nothing to photograph. Depth Layers or Scrubbed Film when the member already has strong pictures
or footage, or wants the lightest page (they also run on old phones).

How this differs from the neighbours: `landing-page-builder` sells (sections, offers, forms); `shoppable-film-site` is a film with
products to buy. Here the **scroll is the camera**: each beat is a place the camera stops, and the words are short.

## Why these (state of the art, December 2026)

- Award sites (Awwwards / FWA SOTD) in 2025-26 lean on: one continuous camera move driven by scroll instead of separate
  sections; real 3D (three.js / React Three Fiber) with a poster-first load; Gaussian splats for real places (World Labs' Spark
  renderer, PlayCanvas SOG format; three.js release notes list a native splat renderer from r186); smooth scroll (Lenis) with GSAP
  ScrollTrigger (all GSAP plugins free since 2025); large serif display type, a progress rail, grain, small mono labels.
- **Splats on the web are practical now:** Spark 2.5 renders millions of splats in three.js on phones (WebGL2, 98% of devices),
  SOG compresses a 1.8M-splat world to about 20 MB and a 350k phone version to about 4 MB.
- **Getting a splat** no longer needs a capture rig: fal's Mundus builds a full world from a sentence or up to 4 photos for $0.50
  (fast draft $0.06); World Labs Marble does the same (API credits from $5, a world about $1.30); a phone scan with Scaniverse
  (free) or Polycam exports PLY/SPZ; Postshot or Brush train one from a video on a desktop GPU.
- **WebGPU** is in all major browsers but the three.js WebGPU renderer still lags WebGL2 on older phones; the runtime stays on
  WebGL2 for reach. Upgrade path: three's `WebGPURenderer` + TSL when the member's audience is desktop-heavy.

## The runtime (templates/world)

One file, `world.js`, drives all three 3D engines from `story.json`:
- a fixed full-screen canvas behind real HTML sections (`.beat`), no scroll-jacking, no pinning;
- the camera follows a smooth curve through every beat's `cam.pos` and `cam.look`; it settles at each beat and glides between;
- a slow drift and (desktop) a pointer lean keep it alive when the reader stops;
- words: the first beat rises in with CSS (instant paint), the rest reveal with GSAP ScrollTrigger; a progress rail on the right;
- **phone/tablet**: a lighter world file, pixel ratio capped at 1.25, the picture lifted (`portraitShift`) so the subject sits above the words;
- **desktop**: the subject slides away from the words (`landscapeShift`, follows each beat's `side`);
- **reduced motion or no WebGL2**: the class `still` shows each beat as a still poster with its words, nothing moves;
- **loading**: the first poster is the first paint; the 3D module loads after the page has painted and fades in when ready; a thin bar shows progress.

## story.json (3D engines)

```json
{
  "engine": "splat",                       // splat | orbit | field
  "lang": "en", "dir": "ltr",              // Hebrew: "he", "rtl"
  "title": "Name | one line", "description": "For search and link previews.",
  "brand": {"name": "Verdel", "bg": "#0e1611", "bg2": "#1b2a20", "ink": "#f4efe3", "accent": "#d8b26a",
            "fontDisplay": "Instrument Serif", "fontBody": "Geist", "fontMono": "Geist Mono"},   // Google Fonts names
  "world":   {"desktop": "assets/world_desktop.sog", "phone": "assets/world_phone.sog", "flipY": true},     // splat only
  "product": {"glb": "assets/product.glb", "position": [0, -1.59, -2.4], "height": 0.5, "rotY": 0,
              "idleSpin": 0.1, "matte": true, "tint": null, "shadow": 0.8},
  "fov": 58, "drift": 0.03, "portraitShift": 0.16, "landscapeShift": 0.16,
  "beats": [
    {"id": "hook", "rail": "Hook", "kicker": "Small label", "title": "A line with one *accent* word.", "body": "One sentence.",
     "side": "left",                        // left (default) | right | center: where the words sit on a wide screen
     "cam": {"pos": [0, 0, 1.2], "look": [0, -0.15, -4], "fov": 46},
     "show": 0,                             // product visible 0..1 (fades and rises in)
     "spin": 0,                             // product turn in degrees at this beat (0 = its front faces +Z; idleSpin sways it a little)
     "dim": 0,                              // splat: darken the world 0..1 so the product pops
     "shape": 0,                            // field: 0 sphere, 1 product surface (or a knot), 2 spiral, 3 ring
     "bg": "#101010", "bg2": "#2a2622", "light": 1.6, "lightAngle": 40,   // orbit: stage colours and key light per beat
     "facts": [["21 days", "of water"]],
     "callouts": [{"label": "Water window", "at": [0, 0.095, 0.135]}]     // points on the product, in metres from its base centre
    }
  ],
  "cta": {"label": "Reserve one", "short": "Reserve", "href": "https://...", "fine": "small print"}
}
```

Numbers between beats are blended by the scroll. Write `*word*` in a title for the accent italic.

## Finding good cameras (splat)

1. `python scripts/splat_web.py --in world.sog --out assets` prints the floor height and which depths are open at eye level.
2. Coordinates: metres, +Y up, the start view looks down -Z from 0,0,0 (fal Mundus and most scans need `"flipY": true`).
3. Build once, then look before writing numbers: `posters.py --probe --cam=0,0,1 --look=0,-0.2,-4 --shot a.png`
   (use `=` when a number is negative), and `posters.py --probe --sheet sheet.png` for every beat at once.
4. Rules that keep a flight good: move 1-3 m per beat; never pass through a wall or a plant (check the sheet); look slightly
   down (eye level is about 1.5 m above the floor); a reveal comes closer and lower with a narrower fov (40-46); the last
   beat pulls back so the whole place and the product are in frame.
5. Put the product where it belongs in the world: standing on the floor (the printed floor height) is the safest; a table
   top needs a top view and a side view to check (`--probe` from above and from the side).
6. Splats look soft up close (under about 0.6 m) and at the edges of what the world saw: keep the camera inside the part
   the start view covered, or use the dev route (8 camera moves) instead of fast.

## Finding good cameras (orbit, field)

Orbit: the product stands at 0,0,0; start 2-2.5 m away at a little above its middle, then circle it (x and z), come close for
details (0.7-0.9 m, fov 35-40) and pull back for the close. Use `spin` for turns the camera cannot make, `bg`/`bg2` and
`lightAngle` to change mood per beat. Field: 4-6 m away; each beat names a `shape`; a top view (`y` 4-5) makes the spiral read.
