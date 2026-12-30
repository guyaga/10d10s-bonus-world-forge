// World Forge 3D runtime: one scroll-driven camera for three engines.
//   splat  - fly through a Gaussian-splat world (Spark), optional GLB product inside it
//   orbit  - a real GLB product on a studio stage, the camera and light move with the story
//   field  - a particle field that morphs between shapes (the product's own surface if a GLB is given)
// Everything comes from the story JSON inlined in index.html (#story-data). Beats are real HTML sections.
// Reduced motion or no WebGL2: the page shows the beat posters instead (class "still"), nothing moves.
// URL helpers: ?poster=N renders beat N exactly (posters.py), &cam=x,y,z&look=x,y,z overrides it (tuning).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const S = JSON.parse(document.getElementById('story-data').textContent);
const root = document.documentElement;
const qs = new URLSearchParams(location.search);
const POSTER = qs.has('poster') ? +qs.get('poster') : null;
const coarse = matchMedia('(pointer: coarse)').matches;
const lite = coarse || innerWidth < 760;                 // phones and tablets: lighter world, lower pixel ratio
const reduce = POSTER === null && matchMedia('(prefers-reduced-motion: reduce)').matches;
const canvas = document.getElementById('gl');
const gl2 = !!document.createElement('canvas').getContext('webgl2');

if (reduce || !gl2 || qs.has('still')) {
  root.classList.add('still');
} else {
  root.classList.add('motion');
  if (POSTER !== null) root.classList.add('poster');
  start().catch(err => { console.error(err); root.classList.replace('motion', 'still'); });
}

async function start() {
  const beats = S.beats;
  const N = beats.length;
  const portrait = () => innerHeight > innerWidth;

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: S.engine !== 'splat', powerPreference: 'high-performance',
    preserveDrawingBuffer: POSTER !== null, alpha: false });
  renderer.setPixelRatio(Math.min(devicePixelRatio, POSTER !== null ? 2 : lite ? 1.25 : 1.75));
  renderer.setSize(innerWidth, innerHeight, false);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  const scene = new THREE.Scene();
  const bg = new THREE.Color(S.brand.bg);
  scene.background = bg.clone();
  const camera = new THREE.PerspectiveCamera(55, innerWidth / innerHeight, 0.03, 200);
  // on a portrait screen the words sit low, so lift the whole picture: the subject lands in the upper part of the screen
  // on a wide screen the subject moves away from the words: words left -> subject right, words right -> subject left
  const sideX = b => (b.side === 'center' ? 0 : b.side === 'right' ? 1 : -1) * (S.landscapeShift ?? 0.16);
  let shiftX = 0;
  const frame = () => portrait()
    ? camera.setViewOffset(innerWidth, innerHeight, 0, innerHeight * (S.portraitShift ?? 0.16), innerWidth, innerHeight)
    : camera.setViewOffset(innerWidth, innerHeight, innerWidth * shiftX, 0, innerWidth, innerHeight);
  frame();

  // ---- camera path: a smooth curve through every beat's position and look-at point
  const V = a => new THREE.Vector3(...a);
  const posCurve = new THREE.CatmullRomCurve3(beats.map(b => V(b.cam.pos)), false, 'centripetal');
  const lookCurve = new THREE.CatmullRomCurve3(beats.map(b => V(b.cam.look)), false, 'centripetal');
  const num = (b, k, d) => (b[k] ?? d);

  // ---- progress bar while the heavy file loads
  const bar = document.querySelector('.load i');
  const setLoad = f => { if (bar) bar.style.transform = `scaleX(${Math.max(0.04, Math.min(1, f))})`; };

  // ---- environment light for meshes (cheap, no HDR file)
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = S.engine === 'splat' ? 0.55 : 0.9;
  const key = new THREE.DirectionalLight(new THREE.Color(S.light?.color || '#fff4e0'), S.light?.intensity ?? 1.6);
  key.position.set(2, 4, 3);
  scene.add(key, new THREE.AmbientLight(0xffffff, 0.15));

  // ---- engines
  let world = null, field = null, stage = null;
  const tasks = [];
  if (S.engine === 'splat') tasks.push(loadSplat());
  let product = null;
  if (S.product?.glb) tasks.push(loadProduct());
  await Promise.all(tasks);
  if (S.engine === 'orbit') stage = makeStage();
  if (S.engine === 'field') field = makeField();

  async function loadSplat() {
    const { SparkRenderer, SplatMesh } = await import('@sparkjsdev/spark');
    const spark = new SparkRenderer({ renderer, lodSplatScale: lite ? 0.5 : 1, maxStdDev: Math.sqrt(lite ? 5 : 8) });
    scene.add(spark);
    world = new SplatMesh({ url: lite ? (S.world.phone || S.world.desktop) : S.world.desktop,
      onProgress: e => e.total && setLoad(e.loaded / e.total * 0.9) });
    if (S.world.flipY) world.quaternion.set(1, 0, 0, 0);   // files whose +Y points down (fal Mundus, many captures)
    if (S.world.position) world.position.set(...S.world.position);
    scene.add(world);
    await world.initialized;
  }

  async function loadProduct() {
    const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
    const gltf = await loader.loadAsync(S.product.glb, e => S.engine !== 'splat' && e.total && setLoad(e.loaded / e.total));
    const obj = gltf.scene;
    const box = new THREE.Box3().setFromObject(obj);
    const size = box.getSize(new THREE.Vector3());
    const s = (S.product.height || 0.4) / size.y;
    obj.scale.setScalar(s);
    box.setFromObject(obj);
    const c = box.getCenter(new THREE.Vector3());
    obj.position.sub(new THREE.Vector3(c.x, box.min.y, c.z));   // stand on its base, centred
    obj.traverse(m => { if (!m.isMesh) return;
      m.material.envMapIntensity = S.product.env ?? 1;
      if (S.product.matte) { m.material.metalness = 0; m.material.metalnessMap = null; m.material.roughness = 0.75; }   // AI models often bake a false metal look
      if (S.product.tint) m.material.color = new THREE.Color(S.product.tint); });
    product = new THREE.Group();
    const spin = new THREE.Group();
    spin.add(obj);
    product.add(spin);
    product.userData.spin = spin;
    product.userData.mats = [];
    obj.traverse(m => { if (m.isMesh) { m.material.transparent = true; product.userData.mats.push(m.material); } });
    product.position.set(...(S.product.position || [0, 0, 0]));
    product.rotation.y = THREE.MathUtils.degToRad(S.product.rotY || 0);
    // soft contact shadow under it
    const cv = document.createElement('canvas'); cv.width = cv.height = 128;
    const g = cv.getContext('2d'); const gr = g.createRadialGradient(64, 64, 4, 64, 64, 64);
    gr.addColorStop(0, 'rgba(0,0,0,0.55)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
    const sh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(cv), transparent: true, depthWrite: false }));
    sh.rotation.x = -Math.PI / 2; sh.position.y = 0.004; sh.renderOrder = 999; sh.material.depthTest = false;   // drawn after the splats so a splat floor cannot hide it sh.scale.setScalar((S.product.height || 0.4) * 1.6);
    product.add(sh); product.userData.shadow = sh.material;
    scene.add(product);
  }

  function makeStage() {
    // a huge sphere with a two-colour gradient that shifts per beat
    const u = { top: { value: new THREE.Color(S.brand.bg) }, bottom: { value: new THREE.Color(S.brand.bg2 || S.brand.bg) } };
    const m = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: u,
      vertexShader: 'varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: 'uniform vec3 top; uniform vec3 bottom; varying vec3 vP; void main(){ float t = smoothstep(-0.6, 0.8, vP.y); gl_FragColor = vec4(mix(bottom, top, t), 1.); #include <colorspace_fragment> }' });
    const sky = new THREE.Mesh(new THREE.SphereGeometry(60, 32, 16), m);
    scene.add(sky);
    // a floor that fades into the backdrop: no visible horizon line
    const floor = new THREE.Mesh(new THREE.CircleGeometry(6, 64), new THREE.ShaderMaterial({ transparent: true, depthWrite: false,
      uniforms: { c: { value: new THREE.Color(S.brand.floor || S.brand.bg2 || S.brand.bg) } },
      vertexShader: 'varying vec2 vU; void main(){ vU = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: 'uniform vec3 c; varying vec2 vU; void main(){ float d = length(vU-.5)*2.; gl_FragColor = vec4(c, smoothstep(1., .15, d)); #include <colorspace_fragment> }' }));
    floor.rotation.x = -Math.PI / 2; floor.position.y = -0.001;
    scene.add(floor);
    return { u };
  }

  function makeField() {
    // particles that morph between shapes: 0 sphere, 1 product surface (or a knot), 2 spiral, 3 ring
    const count = lite ? 22000 : 60000;
    const shapes = [];
    const sphere = new Float32Array(count * 3), spiral = new Float32Array(count * 3), ring = new Float32Array(count * 3), surf = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      const u = Math.random() * 2 - 1, th = Math.random() * Math.PI * 2, r = Math.cbrt(Math.random()) * 1.1;
      sphere.set([r * Math.sqrt(1 - u * u) * Math.cos(th), r * u + 1, r * Math.sqrt(1 - u * u) * Math.sin(th)], i * 3);
      const arm = i % 3, d = Math.pow(Math.random(), 0.6) * 2.4, a = d * 2.2 + arm * 2.094 + (Math.random() - 0.5) * 0.5;
      spiral.set([Math.cos(a) * d, 0.6 + (Math.random() - 0.5) * 0.15 * (3 - d), Math.sin(a) * d], i * 3);
      const ra = Math.random() * Math.PI * 2, rr = 1.6 + (Math.random() - 0.5) * 0.12;
      ring.set([Math.cos(ra) * rr * 0.8, 1 + Math.sin(ra) * rr * 0.8, (Math.random() - 0.5) * 0.08], i * 3);   // stands upright, faces the camera
    }
    // sample the product's own surface, then hide the mesh (the particles ARE the product here)
    let src = null;
    if (product) product.traverse(m => { if (m.isMesh && !src && m.geometry.attributes.position.count > 100) src = m; });
    if (src) {
      src.updateWorldMatrix(true, false);
      const pos = src.geometry.attributes.position, idx = src.geometry.index, tmp = new THREE.Vector3();
      const tri = idx ? idx.count / 3 : pos.count / 3, A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3();
      for (let i = 0; i < count; i++) {
        const t = Math.floor(Math.random() * tri) * 3;
        const ia = idx ? idx.getX(t) : t, ib = idx ? idx.getX(t + 1) : t + 1, ic = idx ? idx.getX(t + 2) : t + 2;
        A.fromBufferAttribute(pos, ia); B.fromBufferAttribute(pos, ib); C.fromBufferAttribute(pos, ic);
        let r1 = Math.random(), r2 = Math.random(); if (r1 + r2 > 1) { r1 = 1 - r1; r2 = 1 - r2; }
        tmp.copy(A).addScaledVector(B.sub(A), r1).addScaledVector(C.sub(A), r2).applyMatrix4(src.matrixWorld);
        surf.set([tmp.x, tmp.y, tmp.z], i * 3);
      }
      product.visible = false;
    } else {
      for (let i = 0; i < count; i++) {
        const t = Math.random() * Math.PI * 2, p = 2, q = 3, r = 1.0 + 0.4 * Math.cos(q * t), j = () => (Math.random() - 0.5) * 0.09;
        surf.set([r * Math.cos(p * t) + j(), 1 + 0.45 * Math.sin(q * t) + j(), r * Math.sin(p * t) + j()], i * 3);
      }
    }
    shapes.push(sphere, surf, spiral, ring);
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(sphere.slice(), 3));
    shapes.forEach((s, k) => geo.setAttribute('s' + k, new THREE.BufferAttribute(s, 3)));
    const seed = new Float32Array(count); for (let i = 0; i < count; i++) seed[i] = Math.random();
    geo.setAttribute('seed', new THREE.BufferAttribute(seed, 1));
    const mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: { uA: { value: 0 }, uB: { value: 1 }, uMix: { value: 0 }, uTime: { value: 0 }, uSize: { value: (lite ? 2.2 : 2.6) * renderer.getPixelRatio() },
        uC1: { value: new THREE.Color(S.brand.accent) }, uC2: { value: new THREE.Color(S.brand.ink) } },
      vertexShader: `attribute vec3 s0; attribute vec3 s1; attribute vec3 s2; attribute vec3 s3; attribute float seed;
        uniform float uA; uniform float uB; uniform float uMix; uniform float uTime; uniform float uSize; varying float vS;
        vec3 pick(float k){ return k < .5 ? s0 : k < 1.5 ? s1 : k < 2.5 ? s2 : s3; }
        void main(){ float m = smoothstep(seed*.35, .65+seed*.35, uMix);
          vec3 p = mix(pick(uA), pick(uB), m);
          float lift = sin(m*3.14159);
          p += lift * vec3(sin(seed*40.+uTime), cos(seed*31.+uTime*.8), sin(seed*17.-uTime)) * .35;
          p += vec3(sin(uTime*.6+seed*12.), cos(uTime*.5+seed*9.), 0.) * .01;
          vec4 mv = modelViewMatrix * vec4(p,1.); gl_Position = projectionMatrix * mv;
          gl_PointSize = uSize * (0.6 + seed) * (3. / -mv.z); vS = seed; }`,
      fragmentShader: `uniform vec3 uC1; uniform vec3 uC2; varying float vS;
        void main(){ vec2 d = gl_PointCoord - .5; float a = smoothstep(.5, 0., length(d)); if (a < .01) discard;
          gl_FragColor = vec4(mix(uC1, uC2, vS) * a, a * .9); }` });
    const pts = new THREE.Points(geo, mat);
    if (S.product?.position) pts.position.set(...S.product.position);
    scene.add(pts);
    return { mat, pts };
  }

  // ---- scroll -> beat progress
  const sections = [...document.querySelectorAll('.beat')];
  let anchors = [];
  const measure = () => {
    const max = document.scrollingElement.scrollHeight - innerHeight;
    anchors = sections.map(s => Math.min(max, Math.max(0, s.offsetTop + s.offsetHeight / 2 - innerHeight / 2)));
    anchors[0] = 0; anchors[N - 1] = max;
  };
  measure();
  const ease = f => f * f * (3 - 2 * f);   // settle at each beat, glide between
  function progress() {
    if (POSTER !== null) return { i: Math.min(POSTER, N - 1), f: 0 };
    const y = scrollY;
    let i = 0;
    while (i < N - 2 && y >= anchors[i + 1]) i++;
    const span = anchors[i + 1] - anchors[i] || 1;
    return { i, f: ease(Math.min(1, Math.max(0, (y - anchors[i]) / span))) };
  }

  // ---- callouts that follow points on the product
  const callouts = [...document.querySelectorAll('.callout')];

  // ---- frame loop
  const camPos = new THREE.Vector3(), camLook = new THREE.Vector3(), tPos = new THREE.Vector3(), tLook = new THREE.Vector3();
  const pointer = { x: 0, y: 0 };
  if (!coarse) addEventListener('pointermove', e => { pointer.x = e.clientX / innerWidth - 0.5; pointer.y = e.clientY / innerHeight - 0.5; }, { passive: true });
  let first = true, frames = 0, last = performance.now();
  const override = qs.get('cam') ? { pos: V(qs.get('cam').split(',').map(Number)), look: V((qs.get('look') || '0,0,-1').split(',').map(Number)) } : null;
  const tmpC = new THREE.Color(), tmpC2 = new THREE.Color();

  renderer.setAnimationLoop(now => {
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    const { i, f } = progress();
    const a = beats[i], b = beats[Math.min(i + 1, N - 1)];
    const t = N > 1 ? (i + f) / (N - 1) : 0;
    posCurve.getPoint(t, tPos); lookCurve.getPoint(t, tLook);
    if (override) { tPos.copy(override.pos); tLook.copy(override.look); }
    // a breath of life: slow drift, and the pointer leans the camera on desktop
    if (POSTER === null && !override) {
      const s = now / 1000, amp = S.drift ?? 0.04;
      tPos.x += Math.sin(s * 0.31) * amp + pointer.x * amp * 2.5;
      tPos.y += Math.sin(s * 0.23) * amp * 0.6 - pointer.y * amp * 1.5;
    }
    const k = first || POSTER !== null ? 1 : 1 - Math.exp(-dt * 5);
    camPos.lerp(tPos, k); camLook.lerp(tLook, k); first = false;
    camera.position.copy(camPos); camera.lookAt(camLook);
    const fovA = num(a.cam, 'fov', S.fov || 55) + (portrait() ? 12 : 0), fovB = num(b.cam, 'fov', S.fov || 55) + (portrait() ? 12 : 0);
    const fov = fovA + (fovB - fovA) * f;
    const sx = sideX(a) + (sideX(b) - sideX(a)) * f;
    if (Math.abs(camera.fov - fov) > 0.01 || (!portrait() && Math.abs(sx - shiftX) > 0.0005)) { camera.fov = fov; shiftX = sx; frame(); camera.updateProjectionMatrix(); }

    const mix = (k2, d) => num(a, k2, d) + (num(b, k2, d) - num(a, k2, d)) * f;
    if (world) {
      const dim = mix('dim', 0);
      world.recolor.setScalar(1 - dim * 0.75);
    }
    if (product && S.engine !== 'field') {
      const show = mix('show', 0);
      product.visible = show > 0.01;
      product.userData.mats.forEach(m => { m.opacity = show; m.transparent = show < 0.99; m.depthWrite = show > 0.5; });
      if (product.userData.shadow) product.userData.shadow.opacity = show * (S.product.shadow ?? 0.8);
      const lift = (1 - show) * 0.25;
      product.position.y = (S.product.position?.[1] || 0) - lift;
      product.userData.spin.rotation.y = THREE.MathUtils.degToRad(mix('spin', 0)) + (POSTER === null ? Math.sin(now / 2600) * (S.product.idleSpin ?? 0.12) * show : 0);   // a gentle sway, never drifts off its set angle
    }
    if (stage) {
      tmpC.set(a.bg || S.brand.bg).lerp(tmpC2.set(b.bg || S.brand.bg), f); stage.u.top.value.copy(tmpC);
      tmpC.set(a.bg2 || S.brand.bg2 || S.brand.bg).lerp(tmpC2.set(b.bg2 || S.brand.bg2 || S.brand.bg), f); stage.u.bottom.value.copy(tmpC);
      key.intensity = mix('light', 1.6);
      key.position.set(Math.cos(mix('lightAngle', 40) * Math.PI / 180) * 4, 4, Math.sin(mix('lightAngle', 40) * Math.PI / 180) * 4);
    }
    if (field) {
      field.mat.uniforms.uA.value = num(a, 'shape', 0); field.mat.uniforms.uB.value = num(b, 'shape', 0);
      field.mat.uniforms.uMix.value = f; field.mat.uniforms.uTime.value = POSTER === null ? now / 1000 : 0;
      field.pts.rotation.y = THREE.MathUtils.degToRad(mix('spin', 0)) + (POSTER === null ? now / 1000 * 0.05 : 0);
    }
    if (a.bgColor || b.bgColor) scene.background.set(a.bgColor || S.brand.bg).lerp(tmpC2.set(b.bgColor || S.brand.bg), f);

    // callouts: beat index i (or i+1) owns them; project their 3D point to the screen
    if (product && callouts.length) {
      camera.updateMatrixWorld(); product.updateMatrixWorld(true);
      callouts.forEach(el => {
        const owner = +el.dataset.beat;
        const w = Math.max(0, 1 - Math.abs(i + f - owner) * 2.2);
        const p = V(JSON.parse(el.dataset.at));
        product.userData.spin.localToWorld(p.multiplyScalar(1));
        p.project(camera);
        el.style.opacity = w.toFixed(3);
        el.style.transform = `translate(${(p.x * 0.5 + 0.5) * innerWidth}px, ${(-p.y * 0.5 + 0.5) * innerHeight}px)`;
      });
    }

    renderer.render(scene, camera);
    frames++;
    if (frames === 3) { root.classList.add('live'); setLoad(1); window.__ready = true; }
    if (POSTER !== null && frames === 24) window.__posterReady = true;
  });

  addEventListener('resize', () => {
    renderer.setSize(innerWidth, innerHeight, false);
    camera.aspect = innerWidth / innerHeight; frame(); camera.updateProjectionMatrix();
    measure();
  });
  if (window.ScrollTrigger) ScrollTrigger.addEventListener('refresh', measure);
}

// ---- words and the progress rail (plain DOM + GSAP, also runs while the world loads)
if (root.classList.contains('motion') && POSTER === null && window.gsap && window.ScrollTrigger) {   // GSAP is loaded (defer) before this module runs
  gsap.registerPlugin(ScrollTrigger);
  if (window.Lenis && !coarse) {
    const lenis = new Lenis({ lerp: 0.1, wheelMultiplier: 0.9 });
    lenis.on('scroll', ScrollTrigger.update);
    gsap.ticker.add(t => lenis.raf(t * 1000));
    gsap.ticker.lagSmoothing(0);
  }
  const secs = [...document.querySelectorAll('.beat')];
  secs.forEach((sec, n) => {
    const copy = sec.querySelector('.copy');
    if (!copy) return;
    const words = copy.querySelectorAll('.w > span');
    const rest = copy.querySelectorAll('.kicker, .body, .cta, .facts');
    const tl = gsap.timeline({ scrollTrigger: { trigger: sec, start: 'top bottom', end: 'bottom top', scrub: 0.6 } });
    if (n === 0) {
      tl.to({}, { duration: 0.6 }).to(copy, { autoAlpha: 0, y: -50, duration: 0.4, ease: 'power1.in' });
    } else {
      tl.from(words, { yPercent: 110, duration: 0.3, ease: 'power3.out', stagger: 0.02 })
        .from(rest, { autoAlpha: 0, y: 24, duration: 0.25, stagger: 0.05 }, '<0.1')
        .to({}, { duration: 0.35 });
      if (n < secs.length - 1) tl.to(copy, { autoAlpha: 0, y: -50, duration: 0.3, ease: 'power1.in' });
      else tl.to({}, { duration: 0.3 });
    }
    ScrollTrigger.create({ trigger: sec, start: 'top center', end: 'bottom center',
      onToggle: s => s.isActive && document.querySelectorAll('.rail li').forEach((li, k) => li.classList.toggle('on', k === n)) });
  });
  const fill = document.querySelector('.rail b');
  if (fill) ScrollTrigger.create({ start: 0, end: 'max', onUpdate: s => fill.style.transform = `scaleY(${s.progress})` });
}
