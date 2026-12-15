/* +3 home page
   1. Dot field: a hexagonal grid of dots across the hero. The dots inside "+3" are bright (the
      plus in yellow); the rest are faint. On load the plus slides and fades in from left to
      right, then the number counts 0 → 1 → 2 → 3; every click (away from links) counts it up again and sends a ripple. The pointer
      nudges the +3 dots a few pixels aside (never far enough to open a gap). The background grid is a fixed image, and
      drawing stops completely whenever the +3 is at rest.
      With reduced motion the field shows a still +3.
   2. Featured carousel: three slides, auto-advance every 7 s, paused while pointing at the numbers or on keyboard focus. */

(() => {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- 1. Dot field ---------- */
  const canvas = document.getElementById('dots');
  const ctx = canvas.getContext('2d');
  const field = canvas.parentElement;
  // Two layers. The background grid is rendered once into a picture and set as the hero's CSS
  // background, so it is an ordinary image. The animated canvas covers only the +3 itself.
  let bgUrl = null;
  const MARGIN = 56;             // room around the +3 for nudges and ripples
  const view = { x: 0, y: 0, w: 0, h: 0 }; // where the animated canvas sits inside the hero
  const css = getComputedStyle(document.documentElement);
  const INK = css.getPropertyValue('--ink').trim() || '#f2f2ef';
  const ACCENT = css.getPropertyValue('--accent').trim() || '#ffe500';
  const FAINT = '#34342f';
  const DIGITS = ['0', '1', '2', '3'];
  const STEP_MS = 260;          // time between numbers when counting
  const PLUS_SWEEP = 550;       // intro: time for the plus to appear, left edge to right edge
  const PLUS_SLIDE = 36;        // intro: how far (px) each plus dot slides in from the left
  const COUNT_AT = 1000;        // intro: the count starts this long after the plus begins

  let W = 0, H = 0, dpr = 1, dots = [], running = false, visible = true;
  const pointer = { x: -9999, y: -9999, active: false };
  const ripples = [];
  // digit -1 = no number showing yet (before the intro count). next: time of the next step, 0 = idle
  const count = { digit: reduce ? 3 : -1, next: 0 };
  const intro = { t0: 0 };
  const inDigit = (d, n) => (n >= 0 ? (d.mask >> n) & 1 : 0);

  function countUp(delay) {
    if (reduce) return;
    setDigit(0);
    count.next = performance.now() + delay;
  }
  function setDigit(n) {
    const prev = count.digit; count.digit = n;
    if (prev === n) return;
    // dots that switch on or off get a small kick, so each number lands with a little burst
    for (const d of dots) {
      if (!d.mask) continue;
      const was = inDigit(d, prev), now = inDigit(d, n);
      if (was !== now) { const a = Math.random() * 6.283; d.vx += Math.cos(a) * 1.2; d.vy += Math.sin(a) * 1.2; }
    }
  }

  function glyphMasks(w, h) {
    // Draw "+" and each digit on offscreen canvases so each dot can ask "am I inside it?"
    const size = Math.min(w * (w < 700 ? 0.78 : 0.56), h * 0.82);
    const make = () => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c.getContext('2d'); };
    const font = `600 ${size}px Geist, "Helvetica Neue", Arial, sans-serif`;
    const probe = make(); probe.font = font;
    const wPlus = probe.measureText('+').width, wThree = probe.measureText('3').width;
    const total = wPlus + wThree * 0.98;
    // Swiss: hang the glyph off the right of the grid on wide screens, centre it on phones
    const x0 = w < 700 ? (w - total) / 2 : w - total - w * 0.04;
    const y = h * (w < 700 ? 0.40 : 0.47);
    const xd = x0 + wPlus * 0.98;
    const draw = (ch, x) => { const g = make(); g.font = font; g.textBaseline = 'middle'; g.fillText(ch, x, y); return g.getImageData(0, 0, w, h).data; };
    const plus = draw('+', x0);
    // every digit is centred in the space the 3 takes, so the count stays in one place
    const digits = DIGITS.map(ch => draw(ch, xd + (wThree - probe.measureText(ch).width) / 2));
    return { plus, digits };
  }

  function build() {
    const r = field.getBoundingClientRect();
    W = Math.round(r.width); H = Math.round(r.height);
    dpr = Math.min(devicePixelRatio || 1, 2);

    const gap = W < 700 ? 13 : W < 1200 ? 16 : 18;
    const rowH = gap * Math.sqrt(3) / 2;
    const m = glyphMasks(W, H);

    // background grid: drawn once on a throwaway canvas, then handed to CSS as an image
    const off = document.createElement('canvas');
    off.width = W * dpr; off.height = H * dpr;
    const g = off.getContext('2d');
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.fillStyle = FAINT; g.beginPath();

    const old = dots; dots = [];
    let row = 0, x0 = Infinity, y0 = Infinity, x1 = 0, y1 = 0;
    for (let y = gap / 2; y < H; y += rowH, row++) {
      for (let x = (row % 2 ? gap / 2 : 0) + gap / 2; x < W; x += gap) {
        const i = ((y | 0) * W + (x | 0)) * 4 + 3;
        const plus = m.plus[i] > 128;
        let mask = 0; // bit k set = this dot is part of digit k
        if (!plus) m.digits.forEach((dm, k) => { if (dm[i] > 128) mask |= 1 << k; });
        if (!plus) { g.moveTo(x + 1.1, y); g.arc(x, y, 1.1, 0, Math.PI * 2); } // static grid dot
        if (!plus && !mask) continue; // only +3 dots are animated
        const still = reduce || old.length > 0; // no intro on a rebuild or with reduced motion
        const d = { hx: x, hy: y, x, y, vx: 0, vy: 0, plus, mask, delay: 0, lit: plus ? (still ? 1 : 0) : 0 };
        if (!plus) d.lit = inDigit(d, count.digit);
        dots.push(d);
        if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
      }
    }
    g.fill();
    if (!reduce && !old.length) {
      // Intro: the plus sweeps in from the left, each dot later the further right it sits
      let px0 = Infinity, px1 = 0;
      for (const d of dots) if (d.plus) { if (d.hx < px0) px0 = d.hx; if (d.hx > px1) px1 = d.hx; }
      for (const d of dots) if (d.plus) { d.delay = ((d.hx - px0) / Math.max(1, px1 - px0)) * PLUS_SWEEP; d.x = d.hx - PLUS_SLIDE; }
      intro.t0 = performance.now();
      count.next = intro.t0 + COUNT_AT; // then the number counts 0 → 3
    }
    off.toBlob(blob => {
      if (!blob) return;
      const url = URL.createObjectURL(blob);
      field.style.backgroundImage = `url(${url})`;
      field.style.backgroundSize = `${W}px ${H}px`;
      field.style.backgroundRepeat = 'no-repeat';
      if (bgUrl) URL.revokeObjectURL(bgUrl);
      bgUrl = url;
    });

    // animated canvas: just the +3 and a margin, never the whole hero
    view.x = Math.max(0, Math.floor(x0 - MARGIN)); view.y = Math.max(0, Math.floor(y0 - MARGIN));
    view.w = Math.min(W, Math.ceil(x1 + MARGIN)) - view.x; view.h = Math.min(H, Math.ceil(y1 + MARGIN)) - view.y;
    const scale = Math.min(dpr, Math.sqrt(4e6 / (view.w * view.h))); // keep it under ~4 megapixels
    canvas.width = Math.round(view.w * scale); canvas.height = Math.round(view.h * scale);
    Object.assign(canvas.style, { left: view.x + 'px', top: view.y + 'px', width: view.w + 'px', height: view.h + 'px', right: 'auto', bottom: 'auto' });
    ctx.setTransform(scale, 0, 0, scale, -view.x * scale, -view.y * scale);
    wake();
  }

  const smooth = x => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));

  function step(now) {
    if (count.next && now >= count.next) {
      setDigit(count.digit + 1);
      count.next = count.digit < 3 ? now + STEP_MS : 0;
    }
    const R = W < 700 ? 90 : 150;
    const R2 = R * R;
    const PUSH = W < 700 ? 8 : 12; // the furthest a dot ever moves from its place, in px
    let busy = ripples.length > 0 || count.next > 0;
    for (const d of dots) {
      const waiting = d.plus && now < intro.t0 + d.delay; // plus dot whose turn hasn't come yet
      if (waiting) busy = true;
      const target = d.plus ? (waiting ? 0 : 1) : inDigit(d, count.digit), diff = target - d.lit;
      if (Math.abs(diff) < 0.004) d.lit = target; else { d.lit += diff * (d.plus ? 0.12 : 0.3); busy = true; }
      // Where this dot wants to be: its place on the grid, nudged a little away from the pointer.
      // The nudge is capped at PUSH, so the cursor bends the +3 like a lens and never opens a hole.
      let tx = waiting ? d.hx - PLUS_SLIDE : d.hx, ty = d.hy;
      if (pointer.active) {
        const dx = d.hx - pointer.x, dy = d.hy - pointer.y, q = dx * dx + dy * dy;
        if (q < R2 && q > 0.01) {
          const dist = Math.sqrt(q), k = smooth(1 - dist / R) * PUSH;
          tx += (dx / dist) * k; ty += (dy / dist) * k;
        }
      }
      let ax = (tx - d.x) * 0.06, ay = (ty - d.y) * 0.06; // spring towards that spot
      for (const rp of ripples) {
        const dx = d.hx - rp.x, dy = d.hy - rp.y, dist = Math.hypot(dx, dy) || 1;
        const band = Math.abs(dist - rp.r);
        if (band < 40) { const f = (1 - band / 40) * rp.power; ax += (dx / dist) * f; ay += (dy / dist) * f; }
      }
      d.vx = (d.vx + ax) * 0.84; d.vy = (d.vy + ay) * 0.84;
      d.x += d.vx; d.y += d.vy;
      if (Math.abs(d.vx) < 0.01 && Math.abs(d.vy) < 0.01 && Math.abs(tx - d.x) < 0.05 && Math.abs(ty - d.y) < 0.05) { d.x = tx; d.y = ty; d.vx = d.vy = 0; }
      else busy = true;
    }
    for (let i = ripples.length - 1; i >= 0; i--) {
      const rp = ripples[i]; rp.r += 14; rp.power *= 0.965;
      if (rp.power < 0.1) ripples.splice(i, 1);
    }
    return busy;
  }

  function draw() {
    ctx.clearRect(view.x, view.y, view.w, view.h);
    const R = W < 700 ? 90 : 150;
    const glyphR = W < 700 ? 2.1 : 2.6;
    // Batch dots by colour and brightness level so the canvas changes fill only a few times a frame.
    // Everything eases (distance from the pointer, digit fades), so nothing pops on or off.
    const LEVELS = 16;
    const plus = Array.from({ length: LEVELS + 1 }, () => []);   // plus dots fading in
    const lit = Array.from({ length: LEVELS + 1 }, () => []);    // digit dots fading in and out
    for (const d of dots) {
      const n = pointer.active ? smooth(1 - Math.hypot(d.x - pointer.x, d.y - pointer.y) / R) : 0;
      if (d.plus) { const P = Math.round(d.lit * LEVELS); if (P > 0) plus[P].push(d.x, d.y, glyphR + n * 1.4); continue; }
      const L = Math.round((d.lit || 0) * LEVELS);
      const rFaint = 1.1, rLit = glyphR + n * 1.4;
      if (L > 0) lit[L].push(d.x, d.y, rFaint + (rLit - rFaint) * (L / LEVELS));
    }
    const paint = (arr, style, alpha = 1) => {
      if (!arr.length) return;
      ctx.fillStyle = style; ctx.globalAlpha = alpha; ctx.beginPath();
      for (let i = 0; i < arr.length; i += 3) { ctx.moveTo(arr[i] + arr[i + 2], arr[i + 1]); ctx.arc(arr[i], arr[i + 1], arr[i + 2], 0, Math.PI * 2); }
      ctx.fill();
    };
    for (let L = 1; L <= LEVELS; L++) paint(lit[L], INK, L / LEVELS);
    for (let P = 1; P <= LEVELS; P++) paint(plus[P], ACCENT, P / LEVELS);
    ctx.globalAlpha = 1;
  }

  function loop(now) {
    if (!running) return;
    const busy = step(now); draw();
    if (busy) requestAnimationFrame(loop);
    else running = false; // everything is at rest: stop drawing until something happens
  }
  function start() { if (reduce || running || !visible || document.hidden) return; running = true; requestAnimationFrame(loop); }
  function stop() { running = false; }
  function wake() { if (reduce) draw(); else start(); }

  const local = e => { const r = field.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
  field.addEventListener('pointermove', e => { const p = local(e); pointer.x = p.x; pointer.y = p.y; pointer.active = true; wake(); });
  field.addEventListener('pointerleave', () => { pointer.active = false; wake(); });
  field.addEventListener('pointerdown', e => {
    if (reduce || e.target.closest('a, button')) return;
    const p = local(e); ripples.push({ x: p.x, y: p.y, r: 0, power: 2.2 });
    countUp(STEP_MS); // count 0 → 3 again
    wake();
  });

  new IntersectionObserver(([en]) => { visible = en.isIntersecting; visible ? start() : stop(); }).observe(field);
  document.addEventListener('visibilitychange', () => (document.hidden ? stop() : start()));
  let resizeTimer;
  addEventListener('resize', () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(build, 150); });

  // Wait for Geist so the glyph masks use the real letterforms
  (document.fonts ? document.fonts.load('600 200px Geist').catch(() => {}) : Promise.resolve())
    .then(build);

  /* ---------- 2. Featured carousel ---------- */
  const tabs = [...document.querySelectorAll('.feature-tabs [role=tab]')];
  const slides = [...document.querySelectorAll('.slide')];
  const featured = document.getElementById('featured');
  const DURATION = 7000;
  let current = 0, timer = null, inView = false;

  let remaining = DURATION, startedAt = 0;
  const tablist = document.querySelector('.feature-tabs');
  // Only pointing at the numbers, or keyboard focus, holds a slide. Hovering the big image does not.
  const held = () => tablist.matches(':hover') || !!featured.querySelector(':focus-visible');

  function show(i, focus) {
    current = (i + slides.length) % slides.length;
    tabs.forEach((t, k) => {
      const on = k === current;
      t.setAttribute('aria-selected', on);
      t.tabIndex = on ? 0 : -1;
      t.classList.remove('is-running', 'is-paused');
      if (on && !reduce && inView) { void t.offsetWidth; t.classList.add('is-running'); if (held()) t.classList.add('is-paused'); }
    });
    slides.forEach((s, k) => { const on = k === current; s.hidden = !on; s.classList.toggle('is-active', on); });
    if (focus) tabs[current].focus();
    remaining = DURATION;
    schedule();
  }
  function schedule() {
    clearTimeout(timer); timer = null;
    if (reduce || !inView || held()) return;
    startedAt = performance.now();
    timer = setTimeout(() => show(current + 1), remaining);
  }
  // Pointing at the numbers, or keyboard focus, holds the slide where it is: the progress line stops in place and carries on from there afterwards.
  function pause() {
    if (timer !== null) { remaining = Math.max(0, remaining - (performance.now() - startedAt)); clearTimeout(timer); timer = null; }
    tabs[current].classList.add('is-paused');
  }
  function resume() { tabs[current].classList.remove('is-paused'); schedule(); }

  tabs.forEach((t, k) => {
    t.addEventListener('click', () => show(k));
    t.addEventListener('keydown', e => {
      if (e.key === 'ArrowRight') { e.preventDefault(); show(current + 1, true); }
      if (e.key === 'ArrowLeft') { e.preventDefault(); show(current - 1, true); }
    });
  });
  const settle = () => { if (held()) pause(); else if (timer === null) resume(); };
  tablist.addEventListener('mouseenter', settle);
  tablist.addEventListener('mouseleave', settle);
  featured.addEventListener('focusin', settle);
  featured.addEventListener('focusout', () => setTimeout(settle, 0));

  // Only rotate while the carousel is on screen, so nobody misses the first slide
  new IntersectionObserver(([en]) => {
    const was = inView; inView = en.isIntersecting;
    if (inView && !was) show(current); else if (!inView) { clearTimeout(timer); timer = null; tabs[current].classList.remove('is-running', 'is-paused'); }
  }, { threshold: 0.35 }).observe(featured);

  show(0);
})();
