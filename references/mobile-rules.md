# Every device

Design the phone first, then let the tablet and laptop open it up. Most visitors arrive on a phone from a link in a chat or a post.

## The phone motion plan (separate, not a shrunk desktop)

- Fewer moving parts: in a `layers` scene only the back and front layer move; distances are about 60% of desktop.
- Pins are shorter (80-100% of a screen) and never back to back. A `video` beat does not pin: it is a 4:5 card that plays when it is on screen.
- Every wide picture has a vertical crop (`phone.focus`) or its own vertical picture (`phone.image`). Check that the subject is in the crop on the board or the phone screenshots.
- Text sits low, over a scrim, inside the safe areas (`env(safe-area-inset-*)`). Headlines from about 2.6 rem; body at least 16 px.
- Tap targets at least 44-48 px. The CTA is reachable with a thumb.

## Touch scrolling, no traps

- No scroll-jacking: native scroll, no wheel or touch listeners that call `preventDefault`, no smooth-scroll libraries, no scroll snapping on story sections.
- No `overflow: hidden` on `html` or `body` (it breaks sticky and can freeze iOS scrolling). `overflow-x: clip` on `body` is the safe way to stop sideways scroll.
- Nothing wider than the screen: check.py reports any element that overflows at 390 px.
- Videos are `muted playsinline` so iOS plays them in place and does not open full-screen.

## Reduced motion

When the visitor's system asks for less motion (`prefers-reduced-motion: reduce`), story.js does nothing but wire the videos: no pins, no scrub, no reveals, videos show a poster with controls and never autoplay. Each beat must still read as a finished still scene; check.py screenshots this mode separately.

## Right to left (Hebrew, Arabic)

- `dir="rtl"` comes from the language. The CSS uses logical properties (`inset-inline-start`, `margin-inline`), so layouts mirror by themselves; sideways motion flips sign in story.js.
- Choose the Hebrew fonts first (`display_rtl`, `body_rtl`); many Latin display faces have no Hebrew.
- Word reveals split on spaces, which keeps Hebrew word order. A headline that mixes Hebrew and English (a brand name, say) is revealed as one block instead, because split words would reorder the English part. Don't split Hebrew into letters.
- Pictures are not mirrored. If a picture's empty space for text is on the wrong side for RTL, use `place: "end"` or a different crop.
- Test it: `build.py --dir rtl` mirrors an English build to check the layout before the Hebrew copy is ready.

## The three check sizes

| Screen | Size | What usually breaks |
|---|---|---|
| Phone | 390 x 844, touch, 3x | crops, text over the subject, pins too long, header covering the headline |
| Tablet | 768 x 1024, touch, 2x | the desktop plan at its narrowest: two-column `steps` text gets tight |
| Laptop | 1440 x 900 | short screens: copy at the bottom collides with the picture's subject |
