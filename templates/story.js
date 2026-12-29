/* World Forge scroll-story engine. Native scroll only (no smooth-scroll hijack), GSAP ScrollTrigger for scenes.
   Two motion plans: desktop/tablet (>=768px) and phone (<768px). Reduced motion or no GSAP = still scenes. */
(() => {
  const root = document.documentElement;
  const rtl = getComputedStyle(root).direction === "rtl";
  const sign = rtl ? -1 : 1;
  const small = matchMedia("(max-width: 767px)");
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- videos: pick the phone or desktop file, load only when near, play only when visible ---------- */
  const videos = [...document.querySelectorAll("video[data-d]")];
  const pick = (v) => {
    const m = small.matches && v.dataset.m;
    const src = m ? v.dataset.m : v.dataset.d;
    v.poster = m ? v.dataset.pm : v.dataset.pd;
    return src;
  };
  videos.forEach((v) => { v.poster = small.matches && v.dataset.pm ? v.dataset.pm : v.dataset.pd; });
  const load = (v) => { if (!v.src) { v.src = pick(v); v.load(); } };
  const near = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { load(e.target); near.unobserve(e.target); } }), { rootMargin: "120% 0px" });
  videos.forEach((v) => near.observe(v));
  if (reduce) {
    videos.forEach((v) => { v.removeAttribute("autoplay"); v.controls = true; });
  } else {
    const seen = new IntersectionObserver((es) => es.forEach((e) => {
      const v = e.target;
      if (v.dataset.scrubbing === "1") return;
      if (e.isIntersecting) { load(v); v.play().catch(() => {}); } else v.pause();
    }), { threshold: 0.35 });
    videos.forEach((v) => seen.observe(v));
  }

  /* ---------- steps: highlight the step in view and swap its picture (works without GSAP too) ---------- */
  document.querySelectorAll(".steps").forEach((box) => {
    const pics = [...box.querySelectorAll(".pic img")];
    const steps = [...box.querySelectorAll(".step")];
    const io = new IntersectionObserver((es) => es.forEach((e) => {
      if (!e.isIntersecting) return;
      const i = steps.indexOf(e.target);
      steps.forEach((s, k) => s.classList.toggle("on", k === i));
      if (pics.length > 1) pics.forEach((p, k) => { p.style.opacity = k === Math.min(i, pics.length - 1) ? 1 : 0; });
    }), { rootMargin: small.matches ? "-58% 0px -12% 0px" : "-45% 0px -45% 0px" });
    steps.forEach((s) => io.observe(s));
  });

  if (reduce || !(window.gsap && window.ScrollTrigger)) return;
  root.classList.add("motion");
  gsap.registerPlugin(ScrollTrigger);
  ScrollTrigger.config({ ignoreMobileResize: true });

  /* split text into words for scroll reveals. Each word rises out of its own mask, so the text keeps
     full contrast at every moment (no faded text for screen readers or contrast checks). Keeps RTL order. */
  // Words become inline blocks, which the browser orders by the page direction. That is right for Hebrew in an RTL page,
  // but it would reverse an English phrase inside Hebrew (or the other way round), so mixed text is revealed whole.
  const mixed = (t) => (rtl ? /[A-Za-z]/ : /[\u0590-\u08FF]/).test(t);
  const words = (el) => {
    if (!el || mixed(el.textContent)) return [];
    if (!el.dataset.split) {
      el.dataset.split = "1";
      const parts = el.textContent.trim().split(/(\s+)/);
      el.textContent = "";
      parts.forEach((t) => {
        if (/^\s+$/.test(t)) { el.append(" "); return; }
        const w = document.createElement("span"); w.className = "w";
        const i = document.createElement("span"); i.className = "wi"; i.textContent = t;
        w.append(i); el.append(w);
      });
    }
    return [...el.querySelectorAll(".wi")];
  };
  const reveal = (el, trigger, start = "top 78%", end = "top 38%") => {
    if (!el) return;
    const w = words(el);
    if (!w.length) {
      gsap.from(el, { clipPath: "inset(0% 0% 100% 0%)", y: 24, ease: "none", scrollTrigger: { trigger: trigger || el, start, end, scrub: true } });
      return;
    }
    gsap.from(w, { yPercent: 105, stagger: 0.06, ease: "none", scrollTrigger: { trigger: trigger || el, start, end, scrub: true } });
  };

  gsap.to(".bar", { scaleX: 1, ease: "none", scrollTrigger: { start: 0, end: "max", scrub: 0.3 } });

  const mm = gsap.matchMedia();
  mm.add({ desk: "(min-width: 768px)", phone: "(max-width: 767px)" }, (ctx) => {
    const { desk } = ctx.conditions;
    const k = desk ? 1 : 0.6; // the phone plan moves less and pins for shorter
    const undo = [];

    document.querySelectorAll(".beat").forEach((beat) => {
      const scene = beat.dataset.scene;
      const stage = beat.querySelector(".stage");
      const media = beat.querySelector(".media");
      const h = beat.querySelector("h1,h2");
      const ps = beat.querySelectorAll(".copy p:not(.kicker)");

      if (scene === "hero") {
        gsap.to(media, { scale: 1, yPercent: 10 * k, ease: "none", startAt: { scale: 1.12 }, scrollTrigger: { trigger: beat, start: "top top", end: "bottom top", scrub: true } });
        // the hero text is there at first paint (it is the largest paint on phones); it only leaves with the scroll
        gsap.to(beat.querySelector(".copy"), { yPercent: -40, opacity: 0, ease: "none", scrollTrigger: { trigger: beat, start: "35% top", end: "90% top", scrub: true } });
      }

      if (scene === "layers") {
        const layers = [...beat.querySelectorAll(".layer")];
        const depth = (beat.dataset.depth || "").split(",").map(Number);
        const tl = gsap.timeline({ scrollTrigger: { trigger: stage, start: "top top", end: `+=${desk ? 160 : 90}%`, pin: true, scrub: true, anticipatePin: 1 } });
        layers.forEach((l, i) => {
          const d = (depth[i] ?? i / Math.max(1, layers.length - 1)) * k;
          if (!desk && i > 0 && i < layers.length - 1) return; // phone: only back and front move
          tl.fromTo(l, { yPercent: 6 * d, scale: 1 + 0.18 * d }, { yPercent: -6 * d, scale: 1 + 0.02 * d, ease: "none" }, 0);
        });
        const lines = beat.querySelectorAll(".lines p");
        // lines "light up" once, one by one, from the soft colour to full ink (contrast-safe, and they stay lit)
        if (lines.length) gsap.from(lines, { color: getComputedStyle(root).getPropertyValue("--soft"), y: 18, stagger: 0.45, duration: 0.7, ease: "power2.out",
          scrollTrigger: { trigger: beat, start: "top 35%", toggleActions: "play none none none" } });
        tl.to({}, { duration: 1 }, 0);
      }

      if (scene === "video") {
        const v = beat.querySelector("video");
        if (desk && beat.dataset.desktop === "scrub" && v) {
          v.dataset.scrubbing = "1"; v.removeAttribute("autoplay"); v.removeAttribute("loop"); v.pause();
          let target = 0;
          const tl = gsap.timeline({ scrollTrigger: { trigger: stage, start: "top top", end: "+=200%", pin: true, scrub: true, anticipatePin: 1,
            onUpdate: (s) => { load(v); target = s.progress * ((v.duration || 0) - 0.05); } } });
          if (h) tl.from(h, { opacity: 0, y: 40, duration: 0.25 }, 0.05);
          if (ps.length) tl.from(ps, { opacity: 0, y: 20, duration: 0.25 }, 0.55);
          tl.to({}, { duration: 1 }, 0);
          const tick = () => { if (v.duration && !v.seeking && Math.abs(v.currentTime - target) > 0.02) v.currentTime += (target - v.currentTime) * 0.3; };
          gsap.ticker.add(tick);
          undo.push(() => { gsap.ticker.remove(tick); v.dataset.scrubbing = ""; });
          return;
        }
        if (v) v.dataset.scrubbing = "";
        gsap.from(media, { scale: 0.92, opacity: 0.4, ease: "none", scrollTrigger: { trigger: media, start: "top 95%", end: "top 45%", scrub: true } });
        reveal(h, beat);
      }

      if (scene === "reveal") {
        const inset = desk ? "inset(28% 34% 28% 34% round 28px)" : "inset(22% 14% 30% 14% round 20px)";
        const tl = gsap.timeline({ scrollTrigger: { trigger: stage, start: "top top", end: `+=${desk ? 150 : 80}%`, pin: true, scrub: true, anticipatePin: 1 } });
        tl.fromTo(media, { clipPath: inset }, { clipPath: "inset(0% 0% 0% 0% round 0px)", ease: "power1.inOut", duration: 1 }, 0)
          .fromTo(media.querySelector("img"), { scale: 1.25 }, { scale: 1, ease: "power1.out", duration: 1 }, 0)
          .from(beat.querySelector(".copy"), { opacity: 0, y: 40, duration: 0.35 }, 0.7);
      }

      if (scene === "steps") {
        const pic = beat.querySelector(".pic img");
        gsap.fromTo(pic, { scale: 1.12, xPercent: 3 * sign * k }, { scale: 1, xPercent: -3 * sign * k, ease: "none", scrollTrigger: { trigger: beat, start: "top bottom", end: "bottom top", scrub: true } });
      }

      if (scene === "close") {
        gsap.fromTo(media, { yPercent: -8 * k, scale: 1.1 }, { yPercent: 0, scale: 1, ease: "none", scrollTrigger: { trigger: beat, start: "top bottom", end: "top top", scrub: true } });
        reveal(h, beat, "top 70%", "top 20%");
      }
    });
    return () => undo.forEach((f) => f());
  });

  // the header button steps aside while the closing call to action is on screen (one action at a time)
  const last = document.querySelector(".beat--close");
  const topBtn = document.querySelector(".top .btn");
  if (last && topBtn) ScrollTrigger.create({ trigger: last, start: "top 60%", end: "bottom top", toggleClass: { targets: topBtn, className: "away" } });

  addEventListener("load", () => ScrollTrigger.refresh());

  /* QA hook used by check.py: scroll to a beat's middle without animation smoothing */
  window.__beats = () => [...document.querySelectorAll(".beat")].map((b) => b.id);
})();
