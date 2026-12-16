/* +3 home page
   1. Dot field: a hexagonal grid of dots across the hero, with the +3 picked out in it (the plus in yellow).
      It has three animations:
        grid   the +3 switched on in the grid; the pointer bends it like a lens.
        swarm  the +3 dots leave the grid, drift as a loose cloud, gather into +3, hold, and loosen again.
        bars   a slow diagonal wave stretches each dot into a bar: dots, to stripes, to nearly solid.
      One yellow dot has escaped and wanders the field. Catching it (click or tap) switches to the next
      animation; the first words of the hint line are a button that does the same for the keyboard.
      On load the plus sweeps in from the left, then the number counts 0 → 1 → 2 → 3; every click (away
      from links) counts it up again and sends a ripple.
      Three layers, to keep it steady: the background grid is an ordinary picture set as the hero's CSS
      background; the animated canvas covers only the area the +3 needs; the stray dot is its own small
      element. In the grid animation drawing stops completely whenever the +3 is at rest.
      On a phone a tap does what a click does, and the dots keep their bulge for a moment after the finger lifts.
      With reduced motion the field shows a still +3 and no stray dot; a tap or click still counts the number, with no movement.
      hero-lab.html is the tryout page this came from.
   2. Featured carousel: three slides, auto-advance every 7 s, paused while pointing at the numbers or on keyboard focus. */

(() => {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- 1. Dot field ---------- */
  const canvas = document.getElementById('dots');
  const ctx = canvas.getContext('2d');
  const field = canvas.parentElement;
  const swap = document.getElementById('swap');
  const css = getComputedStyle(document.documentElement);
  const INK = css.getPropertyValue('--ink').trim() || '#f2f2ef';
  const ACCENT = css.getPropertyValue('--accent').trim() || '#ffe500';
  const FAINT = '#34342f';
  const DIGITS = ['0', '1', '2', '3'];
  const MODES = ['grid', 'swarm', 'bars'];
  const STEP_MS = 260;          // time between numbers when counting
  const PLUS_SWEEP = 550;       // intro: time for the plus to appear, left edge to right edge
  const PLUS_SLIDE = 36;        // intro: how far (px) each plus dot slides in from the left
  const COUNT_AT = 1000;        // intro: the count starts this long after the plus begins

  let W = 0, H = 0, gap = 18, rowH = 16, glyphR = 2.6;
  let glyph = [];                            // the +3 dots: the only ones that move
  let bgUrl = null;                          // the background grid, as a picture handed to CSS
  const MARGIN = 56;                         // room around the +3 for nudges and ripples
  const view = { x: 0, y: 0, w: 0, h: 0, wide: false }; // where the animated canvas sits inside the hero
  const box = { x0: 0, y0: 0, x1: 0, y1: 0 }; // the +3 itself
  let shrinkTimer = 0;
  let mode = 'grid', built = false;
  let running = false, visible = true;
  let swarmT0 = 0, barsT0 = 0;
  const C = { x: 0, y: 0 };                  // centre of the +3
  const pointer = { x: -9999, y: -9999, active: false };
  const ripples = [];
  // digit -1 = no number showing yet (before the intro count). next: time of the next step, 0 = idle
  const count = { digit: reduce ? 3 : -1, next: 0 };
  const intro = { t0: 0 };
  const stray = { x: 0, y: 0, fx: 0, fy: 0, seed: Math.random() * 100, hideUntil: 0, a: 0 };

  const smooth = x => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));
  const inDigit = (d, n) => (n >= 0 ? (d.mask >> n) & 1 : 0);

  function glyphMasks(w, h) {
    // Draw "+" and each digit on offscreen canvases so each dot can ask "am I inside it?"
    const size = Math.min(w * (w < 700 ? 0.78 : 0.56), h * 0.82);
    const make = () => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c.getContext('2d', { willReadFrequently: true }); };
    const font = `600 ${size}px Geist, "Helvetica Neue", Arial, sans-serif`;
    const probe = make(); probe.font = font;
    const wPlus = probe.measureText('+').width, wThree = probe.measureText('3').width;
    const total = wPlus + wThree * 0.98;
    // Swiss: hang the glyph off the right of the grid on wide screens, centre it on phones
    const x0 = w < 700 ? (w - total) / 2 : w - total - w * 0.04;
    const y = h * (w < 700 ? 0.40 : 0.47);
    const xd = x0 + wPlus * 0.98;
    const draw = (ch, x) => { const g = make(); g.font = font; g.textBaseline = 'middle'; g.fillText(ch, x, y); return g.getImageData(0, 0, w, h).data; };
    // every digit is centred in the space the 3 takes, so the count stays in one place
    return { plus: draw('+', x0), digits: DIGITS.map(ch => draw(ch, xd + (wThree - probe.measureText(ch).width) / 2)) };
  }

  function measure() {
    const r = field.getBoundingClientRect();
    W = Math.round(r.width); H = Math.round(r.height);
    gap = W < 700 ? 13 : W < 1200 ? 16 : 18;
    rowH = gap * Math.sqrt(3) / 2;
    glyphR = W < 700 ? 2.1 : 2.6;
  }

  // Background grid: drawn once on a throwaway canvas, then handed to CSS as an image. It holds every
  // dot, the +3's own places included, so the grid is whole when the swarm has left home. It does not
  // need the font, so it is drawn the moment the script runs: the hero never sits empty waiting for it.
  let gridKey = '';
  function grid() {
    const key = W + 'x' + H; if (key === gridKey) return; gridKey = key;
    const dpr = Math.min(devicePixelRatio || 1, 2);
    const off = document.createElement('canvas'); off.width = W * dpr; off.height = H * dpr;
    const g = off.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.fillStyle = FAINT; g.beginPath();
    let row = 0;
    for (let y = gap / 2; y < H; y += rowH, row++)
      for (let x = (row % 2 ? gap / 2 : 0) + gap / 2; x < W; x += gap) { g.moveTo(x + 1.1, y); g.arc(x, y, 1.1, 0, 6.283); }
    g.fill();
    off.toBlob(blob => {
      if (!blob || key !== gridKey) return;
      const url = URL.createObjectURL(blob);
      field.style.backgroundImage = `url(${url})`;
      field.style.backgroundSize = `${W}px ${H}px`;
      field.style.backgroundRepeat = 'no-repeat';
      if (bgUrl) URL.revokeObjectURL(bgUrl);
      bgUrl = url;
    });
  }

  function build() {
    measure(); grid();
    const m = glyphMasks(W, H);

    const first = !built && !reduce; // the intro plays once, never on a resize
    glyph = [];
    box.x0 = box.y0 = Infinity; box.x1 = box.y1 = 0;
    let row = 0, sx = 0, sy = 0, px0 = Infinity, px1 = 0;
    for (let y = gap / 2; y < H; y += rowH, row++) {
      for (let x = (row % 2 ? gap / 2 : 0) + gap / 2; x < W; x += gap) {
        const i = ((y | 0) * W + (x | 0)) * 4 + 3;
        const plus = m.plus[i] > 128;
        let mask = 0; // bit k set = this dot is part of digit k
        if (!plus) m.digits.forEach((dm, k) => { if (dm[i] > 128) mask |= 1 << k; });
        if (!plus && !mask) continue; // only +3 dots are animated
        if (x < box.x0) box.x0 = x; if (x > box.x1) box.x1 = x; if (y < box.y0) box.y0 = y; if (y > box.y1) box.y1 = y;
        const u = 0.3 + Math.random() * 0.7;
        glyph.push({ hx: x, hy: y, x, y, vx: 0, vy: 0, plus, mask, delay: 0, lit: plus ? (first ? 0 : 1) : inDigit({ mask }, count.digit), len: 0, wd: 0,
          u, p1: Math.random() * 6.283, p2: Math.random() * 6.283, p3: Math.random() * 6.283, w1: 0.25 + Math.random() * 0.35, w2: 0.5 + Math.random() * 0.5 });
        sx += x; sy += y;
        if (plus) { if (x < px0) px0 = x; if (x > px1) px1 = x; }
      }
    }
    C.x = sx / glyph.length; C.y = sy / glyph.length;
    if (first) {
      // Intro: the plus sweeps in from the left, each dot later the further right it sits
      for (const d of glyph) if (d.plus) { d.delay = ((d.hx - px0) / Math.max(1, px1 - px0)) * PLUS_SWEEP; d.x = d.hx - PLUS_SLIDE; }
      intro.t0 = performance.now();
      count.next = intro.t0 + COUNT_AT; // then the number counts 0 → 3
      stray.hideUntil = intro.t0 + 2600; // the stray dot turns up once the +3 has landed
    }
    built = true;
    setView(mode === 'swarm');
    wake();
  }

  // The animated canvas is only as big as the animation needs: tight around the +3, or wider for the swarm's cloud.
  function setView(wide) {
    let x0 = box.x0 - MARGIN, y0 = box.y0 - MARGIN, x1 = box.x1 + MARGIN, y1 = box.y1 + MARGIN;
    if (wide) { x0 = Math.min(x0, C.x - W * 0.46); x1 = Math.max(x1, C.x + W * 0.46); y0 = Math.min(y0, C.y - H * 0.24); y1 = Math.max(y1, C.y + H * 0.24); }
    view.x = Math.max(0, Math.floor(x0)); view.y = Math.max(0, Math.floor(y0));
    view.w = Math.min(W, Math.ceil(x1)) - view.x; view.h = Math.min(H, Math.ceil(y1)) - view.y; view.wide = wide;
    const dpr = Math.min(devicePixelRatio || 1, 2);
    const scale = Math.min(dpr, Math.sqrt(3.5e6 / (view.w * view.h))); // keep it under ~3.5 megapixels
    canvas.width = Math.round(view.w * scale); canvas.height = Math.round(view.h * scale);
    Object.assign(canvas.style, { left: view.x + 'px', top: view.y + 'px', width: view.w + 'px', height: view.h + 'px', right: 'auto', bottom: 'auto' });
    ctx.setTransform(scale, 0, 0, scale, -view.x * scale, -view.y * scale);
    if (built) draw(performance.now());
  }

  /* ---- switching animation ---- */
  function setMode(next, ox, oy) {
    if (next === mode) return;
    mode = next;
    swarmT0 = barsT0 = performance.now();
    ripples.push({ x: ox ?? C.x, y: oy ?? C.y, r: 0, power: 5 });
    clearTimeout(shrinkTimer);
    if (mode === 'swarm') setView(true);
    else if (view.wide) shrinkTimer = setTimeout(() => setView(false), 1800); // let the swarm fly home first
    wake();
  }
  const nextMode = (ox, oy) => setMode(MODES[(MODES.indexOf(mode) + 1) % MODES.length], ox, oy);

  function countUp(delay) {
    setDigit(0);
    count.next = performance.now() + delay;
  }
  function setDigit(n) {
    const prev = count.digit; count.digit = n;
    if (prev === n || reduce) return;
    // dots that switch on or off get a small kick, so each number lands with a little burst
    for (const d of glyph) {
      if (d.plus) continue;
      if (inDigit(d, prev) !== inDigit(d, n)) { const a = Math.random() * 6.283; d.vx += Math.cos(a) * 1.2; d.vy += Math.sin(a) * 1.2; }
    }
  }

  /* how gathered the swarm is, 0 = loose cloud, 1 = the +3. One cycle: loose, gather, hold, loosen. */
  function gather(now) {
    const t = ((now - swarmT0) / 1000) % 11.5;
    if (t < 3.2) return 0;
    if (t < 5.2) return smooth((t - 3.2) / 2);
    if (t < 9.4) return 1;
    return 1 - smooth((t - 9.4) / 2.1);
  }

  function step(now) {
    const t = now / 1000;
    if (count.next && now >= count.next) { setDigit(count.digit + 1); count.next = count.digit < 3 ? now + STEP_MS : 0; }

    let busy = mode !== 'grid' || ripples.length > 0 || count.next > 0;
    const g = mode === 'swarm' ? gather(now) : 1;
    const R = W < 700 ? 90 : 150, R2 = R * R;
    // grid and bars: the nudge is capped, so the cursor bends the +3 like a lens and never opens a hole. swarm: a loose cloud scatters.
    const push = mode === 'swarm' ? 12 + 70 * (1 - g) : (W < 700 ? 8 : 12);
    const k = mode === 'swarm' ? 0.03 + 0.03 * g : 0.06, damp = mode === 'swarm' ? 0.9 - 0.06 * g : 0.84;

    for (const d of glyph) {
      const waiting = d.plus && now < intro.t0 + d.delay; // plus dot whose turn hasn't come yet
      const digit = mode === 'swarm' && !count.next ? 3 : count.digit;
      const target = d.plus ? (waiting ? 0 : 1) : inDigit(d, digit);
      if (waiting) busy = true;
      const diff = target - d.lit;
      if (Math.abs(diff) < 0.004) d.lit = target; else { d.lit += diff * (d.plus ? 0.12 : 0.3); busy = true; }

      let tx = waiting ? d.hx - PLUS_SLIDE : d.hx, ty = d.hy;
      if (mode === 'swarm' && g < 1) {
        // loose: a wide, shallow band of drifting dots around the middle of the +3
        const ox = W * 0.30 * d.u * (Math.sin(t * d.w1 + d.p1) + 0.45 * Math.sin(t * d.w2 + d.p2));
        const oy = H * 0.13 * d.u * (Math.cos(t * d.w1 * 1.3 + d.p3) + 0.4 * Math.sin(t * d.w2 * 0.7 + d.p1));
        tx = d.hx * g + (C.x + ox) * (1 - g); ty = d.hy * g + (C.y + oy) * (1 - g);
      }
      if (pointer.active) {
        const dx = (mode === 'swarm' ? d.x : d.hx) - pointer.x, dy = (mode === 'swarm' ? d.y : d.hy) - pointer.y, q = dx * dx + dy * dy;
        if (q < R2 && q > 0.01) { const dist = Math.sqrt(q), f = smooth(1 - dist / R) * push; tx += (dx / dist) * f; ty += (dy / dist) * f; }
      }
      let ax = (tx - d.x) * k, ay = (ty - d.y) * k; // spring towards that spot
      for (const rp of ripples) {
        const dx = d.x - rp.x, dy = d.y - rp.y, dist = Math.hypot(dx, dy) || 1, band = Math.abs(dist - rp.r);
        if (band < 50) { const f = (1 - band / 50) * rp.power; ax += (dx / dist) * f; ay += (dy / dist) * f; }
      }
      d.vx = (d.vx + ax) * damp; d.vy = (d.vy + ay) * damp;
      d.x += d.vx; d.y += d.vy;
      if (Math.abs(d.vx) < 0.01 && Math.abs(d.vy) < 0.01 && Math.abs(tx - d.x) < 0.05 && Math.abs(ty - d.y) < 0.05) { d.x = tx; d.y = ty; d.vx = d.vy = 0; }
      else busy = true;

      // bars: a slow diagonal wave takes each dot from a dot, to a stripe, to nearly solid
      let len = 0, wd = 0;
      if (mode === 'bars') {
        const p = smooth(0.5 + 0.62 * Math.sin((now - barsT0) / 1000 * 0.9 - (d.hx * 0.0045 + d.hy * 0.003) - 1.2));
        len = p * gap * 1.02; wd = p * (rowH * 0.86 - glyphR * 2);
      }
      d.len += (len - d.len) * 0.14; d.wd += (wd - d.wd) * 0.14;
      if (d.len < 0.05 && !len) d.len = d.wd = 0; else if (mode !== 'bars') busy = true;
    }

    for (let i = ripples.length - 1; i >= 0; i--) { const rp = ripples[i]; rp.r += 14; rp.power *= 0.965; if (rp.power < 0.1) ripples.splice(i, 1); }

    return busy;
  }

  // the direction the bars lean: along the grid's own diagonal, up and to the right
  const BX = 0.5, BY = -Math.sqrt(3) / 2;

  function draw(now) {
    ctx.clearRect(view.x, view.y, view.w, view.h);
    const R = W < 700 ? 90 : 150;

    // the +3
    const g = mode === 'swarm' ? gather(now) : 1, loose = mode === 'swarm' ? 1 - g : 0;
    ctx.lineCap = 'round';
    for (const d of glyph) {
      const a = d.lit;
      if (a < 0.03) continue; // an unlit dot is just part of the grid behind
      const n = pointer.active ? smooth(1 - Math.hypot(d.x - pointer.x, d.y - pointer.y) / R) : 0;
      const r = (1.1 + (glyphR - 1.1) * a) * (1 - 0.4 * loose) + n * 1.4;
      ctx.globalAlpha = Math.min(1, a) * (1 - 0.25 * loose * (1 - d.u));
      const col = d.plus ? ACCENT : INK;
      if (d.len > 0.4) {
        const h = d.len / 2;
        ctx.strokeStyle = col; ctx.lineWidth = r * 2 + d.wd; ctx.beginPath();
        ctx.moveTo(d.x - BX * h, d.y - BY * h); ctx.lineTo(d.x + BX * h, d.y + BY * h); ctx.stroke();
      } else { ctx.fillStyle = col; ctx.beginPath(); ctx.arc(d.x, d.y, r, 0, 6.283); ctx.fill(); }
    }
    ctx.globalAlpha = 1;

  }

  function loop(now) {
    if (!running) return;
    const busy = step(now); draw(now);
    if (busy) requestAnimationFrame(loop);
    else running = false; // everything is at rest: stop drawing until something happens
  }
  function start() { if (!visible || document.hidden || !built) return; roam(); if (running) return; running = true; requestAnimationFrame(loop); }
  function stop() { running = false; roaming = false; }
  function wake() { start(); }

  /* The stray dot is its own small element, moved with a transform, so it costs almost nothing to keep
     wandering while the +3 is at rest. A slow wander that shies away from the pointer, but not fast enough to escape. */
  const strayEl = document.createElement('span');
  strayEl.className = 'stray'; strayEl.setAttribute('aria-hidden', 'true');
  if (!reduce) field.appendChild(strayEl);
  let roaming = false;
  function roam() { if (roaming || reduce) return; roaming = true; requestAnimationFrame(wander); }
  function wander(now) {
    if (!roaming) return;
    const s = now / 2000 + stray.seed;
    const bx = W * (0.5 + 0.40 * Math.sin(s * 0.31) * Math.cos(s * 0.07)), by = H * (0.5 + 0.27 * Math.sin(s * 0.43 + 1.7));
    let fx = 0, fy = 0;
    if (pointer.active) { const dx = bx + stray.fx - pointer.x, dy = by + stray.fy - pointer.y, dist = Math.hypot(dx, dy) || 1; if (dist < 130) { const f = smooth(1 - dist / 130) * 60; fx = (dx / dist) * f; fy = (dy / dist) * f; } }
    stray.fx += (fx - stray.fx) * 0.05; stray.fy += (fy - stray.fy) * 0.05;
    stray.x = Math.max(16, Math.min(W - 16, bx + stray.fx)); stray.y = Math.max(90, Math.min(H - 16, by + stray.fy));
    stray.a = now > stray.hideUntil ? 1 : 0;
    strayEl.style.transform = `translate(${stray.x.toFixed(1)}px, ${stray.y.toFixed(1)}px)`;
    strayEl.style.opacity = stray.a;
    requestAnimationFrame(wander);
  }

  const local = e => { const r = field.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
  const nearStray = (p, touch) => !reduce && stray.a > 0.5 && Math.hypot(p.x - stray.x, p.y - stray.y) < (touch ? 52 : 30);
  const caught = (x, y) => { stray.hideUntil = performance.now() + 1100; stray.a = 0; strayEl.style.opacity = 0; setTimeout(() => { stray.seed += 7 + Math.random() * 20; }, 400); nextMode(x, y); };
  let lingerTimer = 0; // on a phone the bulge under the finger stays a moment after it lifts
  const letGo = () => { pointer.active = false; wake(); };
  field.addEventListener('pointermove', e => {
    if (reduce) return;
    const p = local(e); pointer.x = p.x; pointer.y = p.y; pointer.active = true;
    field.style.cursor = nearStray(p) ? 'pointer' : '';
    wake();
  });
  field.addEventListener('pointerleave', e => { if (e.pointerType !== 'touch') letGo(); });
  field.addEventListener('pointercancel', letGo); // the page started to scroll
  field.addEventListener('pointerup', e => { if (e.pointerType === 'touch') { clearTimeout(lingerTimer); lingerTimer = setTimeout(letGo, 450); } });
  field.addEventListener('pointerdown', e => {
    if (e.target.closest('a, button')) return;
    if (reduce) { countUp(STEP_MS); wake(); return; } // reduced motion: the number counts, nothing moves
    const touch = e.pointerType === 'touch';
    clearTimeout(lingerTimer);
    const p = local(e); pointer.x = p.x; pointer.y = p.y; pointer.active = true;
    if (nearStray(p, touch)) { caught(p.x, p.y); return; }
    ripples.push({ x: p.x, y: p.y, r: 0, power: touch ? 3.2 : 2.2 });
    countUp(STEP_MS); // count 0 → 3 again
    if (mode === 'swarm') swarmT0 = performance.now() - 3200; // and pull a loose swarm together
    wake();
  });
  // the keyboard's way to catch the dot
  if (swap) swap.addEventListener('click', () => { if (reduce) return; caught(stray.x, stray.y); });

  new IntersectionObserver(([en]) => { visible = en.isIntersecting; visible ? start() : stop(); }).observe(field);
  document.addEventListener('visibilitychange', () => (document.hidden ? stop() : start()));
  let resizeTimer;
  // Phones fire resize whenever the address bar slides in or out; only rebuild when the hero really changed size.
  addEventListener('resize', () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => { const r = field.getBoundingClientRect(); if (Math.round(r.width) !== W || Math.round(r.height) !== H) build(); }, 150);
  });
  // touch screens: say "tap"
  if (swap && matchMedia('(hover: none)').matches) { swap.textContent = 'Tap the yellow dot'; const tail = document.getElementById('hint-tail'); if (tail) tail.textContent = ' · Tap to count'; }

  window.__hero = { get state() { return { mode, running, glyph: glyph.length, digit: count.digit, stray: { x: Math.round(stray.x), y: Math.round(stray.y), a: +stray.a.toFixed(2) } }; } };

  measure(); grid(); // the grid straight away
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

  // Swipe sideways on the slides (finger, pen or a mouse drag) for the next or previous one.
  const deck = document.querySelector('.slides');
  let sx = null, sy = 0, swiped = false;
  deck.addEventListener('pointerdown', e => { if (e.target.closest('.feature-tabs')) return; sx = e.clientX; sy = e.clientY; swiped = false; });
  deck.addEventListener('pointerup', e => {
    if (sx === null) return;
    const dx = e.clientX - sx, dy = e.clientY - sy; sx = null;
    if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy) * 1.5) { swiped = true; show(current + (dx < 0 ? 1 : -1)); }
  });
  deck.addEventListener('pointercancel', () => { sx = null; });
  deck.addEventListener('click', e => { if (swiped) { e.preventDefault(); swiped = false; } }, true); // a swipe is not a tap on the link
  deck.addEventListener('dragstart', e => e.preventDefault());

  // Only rotate while the carousel is on screen, so nobody misses the first slide
  new IntersectionObserver(([en]) => {
    const was = inView; inView = en.isIntersecting;
    if (inView && !was) show(current); else if (!inView) { clearTimeout(timer); timer = null; tabs[current].classList.remove('is-running', 'is-paused'); }
  }, { threshold: 0.35 }).observe(featured);

  show(0);
})();
