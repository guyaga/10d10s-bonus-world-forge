# Pro checklist (run before showing any result)

Go through every line yourself, with the screenshots and recordings from `check.py` open. Fix, rebuild, check again.
Show the member the result only when every line passes, or say plainly which line does not and why.

## Story
- [ ] The hook works with the sound off and no context: one image, one line, and the reader wants the next screen.
- [ ] Every beat has one job and one line (4-12 words). No beat repeats another's picture or camera.
- [ ] The camera move itself carries meaning (closer = intimacy, up = hope/scale, pull back = the close). Not just "moving".
- [ ] The product, service or idea appears at the reveal, not before (unless the member chose a product-first hook).
- [ ] Nothing invented: every number, claim, review and name is the member's. Missing proof is asked for, not written.
- [ ] One action at the end, one verb, a real link.

## Picture
- [ ] Phone (390x844): every beat's subject sits above the words; nothing important under the header or the rail.
- [ ] Tablet (768x1024) and laptop (1440x900): the subject sits on the opposite side of the words.
- [ ] Words read on every beat (the shade behind them is enough; the accent colour is readable on that beat's picture).
- [ ] Splat: no camera passes through a wall or plant; no beat shows the blurry edge of the world; nothing up close is mush.
- [ ] Product: stands on something (floor, table, plinth) with its shadow, or floats on purpose (dimmed world, a clear reveal).
- [ ] Product: colours match the member's real product (fix with `matte` / `tint`, or a better photo and a new model).
- [ ] Type: two families, a display face with character; no more than three sizes on a screen.

## Motion
- [ ] Scroll a full pass on a real phone (or the phone recording): no jumps, no stalls, the camera settles at each beat.
- [ ] No scroll-jacking: the page scrolls at the reader's speed; touch scrolling is native.
- [ ] Reduced motion: every beat shows a finished still with its words (`check/phone-reduced-motion/`).
- [ ] The first paint is the poster and the hook words, before any 3D.

## Speed and quality
- [ ] build output: first view under 450 KB; phone 3D files under 7 MB; desktop under 16 MB.
- [ ] check.py: no console errors, no missing files, no sideways scroll, CLS under 0.1, 3D ready in a few seconds.
- [ ] Lighthouse mobile on the **draft link** (compressed): Accessibility 95+, SEO 90+, Best practices 90+.
  Performance is usually 50-80 for a 3D page on Lighthouse's slow-4G simulation; the poster-first load keeps LCP low.
  Under 50: lighter phone world, smaller GLB, fewer fonts.
- [ ] Title, description and the share picture (first poster) are set; `lang` and `dir` are right (Hebrew: `he`, `rtl`).
