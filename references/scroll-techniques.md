# Scroll techniques and story.json

`build.py` turns `story.json` into a page with `templates/story.css` and `templates/story.js` (GSAP 3.13 + ScrollTrigger, self-hosted when it can be downloaded, else jsDelivr). Six scenes cover almost every story. Change the CSS and JS per story when the idea needs it; the scenes are a floor, not a ceiling. Load the `gsap` skill before writing new GSAP code, and the `taste-skill` before restyling.

## The six scenes

| Scene | Desktop / tablet (>= 768 px) | Phone (< 768 px) | Without motion |
|---|---|---|---|
| `hero` | picture settles from 1.12 to 1 and drifts down; headline words rise in on load; copy fades as you leave | same, smaller distances | still picture + text |
| `layers` | pinned for 160% of a screen; each layer moves by its depth; lines light up one by one | pinned for 90%; only back and front layer move | stacked still layers |
| `video` | `"desktop": "scrub"`: pinned for 200%, scroll drives the clip's time; or `"enter"`: plays when on screen | a 4:5 card that plays muted when on screen, text under it, no pin | poster + controls |
| `reveal` | pinned 150%; the picture opens from a framed window to full screen; copy arrives at the end | pinned 80%, smaller frame | full picture + text |
| `steps` | two columns, the picture sticks (CSS sticky, not a pin) while steps scroll past; the step in view lights up; a step `image` swaps the picture | picture sticks to the top 54% of the screen, steps pass under it | all steps visible |
| `close` | picture eases in, headline words reveal with the scroll, CTA button | same | still |

Plus a thin progress bar and a fixed header with the brand, the language switch and a short CTA.

## story.json

```json
{
  "lang": "en", "langs": ["en", "he"],
  "title": "Tidra - the bottle that keeps count", "description": "...", "footer": "Tidra is an invented brand for a demo.",
  "brand": {"name": "Tidra", "logo": "brand/logo.svg"},
  "theme": {"bg": "#0c1a1d", "ink": "#eef3f0", "soft": "#9db3ae", "accent": "#8fe3cc",
            "display": "Fraunces", "body": "Inter", "fonts": "https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,600&family=Inter:wght@400;600&display=swap",
            "display_rtl": "Frank Ruhl Libre", "body_rtl": "Assistant", "fonts_rtl": "https://fonts.googleapis.com/css2?family=...&display=swap"},
  "assets": "assets", "clips": "clips",
  "cta": {"label": "Join the first batch", "short": "Join", "href": "https://example.com/join"},
  "ui": {"cue": {"en": "Scroll"}},
  "beats": [
    {"id": "hook", "scene": "hero", "image": "hook.png", "phone": {"focus": 0.62}, "place": "start",
     "title": "Three o'clock. Still on your first sip.", "text": "...", "alt": "A desk in late sun, a bottle half full"},
    {"id": "problem", "scene": "layers", "layers": ["problem_layer0.png", "problem_layer1.png"], "depth": [0.2, 1],
     "title": "...", "lines": ["...", "...", "..."]},
    {"id": "turn", "scene": "video", "video": "turn.mp4", "desktop": "scrub", "loop": false, "phone": {"focus": 0.5}, "title": "...", "text": "..."},
    {"id": "reveal", "scene": "reveal", "image": "reveal.png", "place": "center", "title": "...", "text": "..."},
    {"id": "details", "scene": "steps", "image": "details.png", "title": "...", "steps": [{"title": "...", "text": "...", "image": "optional.png"}]},
    {"id": "close", "scene": "close", "image": "close.png", "title": "...", "text": "..."}
  ]
}
```

- Any text field can be a string or `{"en": "...", "he": "..."}`. Each extra language in `langs` builds into its own folder (`/he/`), right to left for he/ar/fa, with a switch link in the header.
- `place`: `start` (default, bottom inline-start), `end`, `center`, plus `top` to lift the text to the top (e.g. `"top center"`).
- `phone.focus` (0-1 from left to right, and `focus_y`) is where the subject is: it picks the 9:16 crop for phones and keeps the subject in frame on portrait tablets. Check it on the visuals board, which draws the phone crop on every picture; `phone.image` uses a dedicated vertical picture instead; `phone.place` (`top` or `bottom`) moves the text on phones and portrait tablets, when the crop puts the subject where the text would sit.
- `"css": "story.css"` adds a CSS file for this story (an idea-specific detail, a texture, a type tweak); `"js": "story.js"` replaces the scene engine with your edited copy of `templates/story.js`.

## Rules that keep it smooth

- Native scroll only. No smooth-scroll libraries, no `normalizeScroll`, no scroll snapping on story sections. The visitor's finger is always in charge.
- Pins stay short (desktop <= 200% of a screen, phone <= 100%) and only on scenes that change while pinned. Never pin two scenes back to back on a phone.
- Animate `transform`, `opacity` and `clip-path` only. Never `top/left/width/height`.
- Use `100svh` for full-screen stages (no jump when the phone's address bar hides), and `ScrollTrigger.config({ignoreMobileResize: true})`.
- Everything readable without JavaScript: animations start from a visible state set by CSS and GSAP only animates *from* a hidden state when it runs.
- `gsap.matchMedia()` holds the desktop and phone plans, and cleans up when the screen size crosses 768 px.
- Scrubbed video: encoded with a keyframe every 8 frames (build.py does it) and eased toward the scroll position each frame; phones never scrub (they play on enter).
