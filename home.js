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
      The background grid is drawn once and reused. Drawing stops while the hero is off screen.
      With reduced motion the field shows a still +3 and no stray dot.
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
  let glyph = [], back = [];                 // +3 dots (they move) and background dots (they stay put)
  let bg = null, backA = 1, backBusy = false; // the background grid as a picture, and how strongly it shows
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

  function build() {
    const r = field.getBoundingClientRect();
    W = Math.round(r.width); H = Math.round(r.height);
    const dpr = Math.min(devicePixelRatio || 1, 2);
    const scale = Math.min(dpr, Math.sqrt(4e6 / (W * H))); // keep it under ~4 megapixels
    canvas.width = Math.round(W * scale); canvas.height = Math.round(H * scale);
    Object.assign(canvas.style, { left: '0', top: '0', width: W + 'px', height: H + 'px' });
    ctx.setTransform(scale, 0, 0, scale, 0, 0);

    gap = W < 700 ? 13 : W < 1200 ? 16 : 18;
    rowH = gap * Math.sqrt(3) / 2;
    glyphR = W < 700 ? 2.1 : 2.6;
    const m = glyphMasks(W, H);

    // background grid: drawn once into a picture, then stamped onto the canvas each frame
    bg = document.createElement('canvas'); bg.width = canvas.width; bg.height = canvas.height;
    const g = bg.getContext('2d'); g.setTransform(scale, 0, 0, scale, 0, 0);
    g.fillStyle = FAINT; g.beginPath();

    const first = !built && !reduce; // the intro plays once, never on a resize
    glyph = []; back = [];
    let row = 0, sx = 0, sy = 0, px0 = Infinity, px1 = 0;
    for (let y = gap / 2; y < H; y += rowH, row++) {
      for (let x = (row % 2 ? gap / 2 : 0) + gap / 2; x < W; x += gap) {
        const i = ((y | 0) * W + (x | 0)) * 4 + 3;
        const plus = m.plus[i] > 128;
        let mask = 0; // bit k set = this dot is part of digit k
        if (!plus) m.digits.forEach((dm, k) => { if (dm[i] > 128) mask |= 1 << k; });
        if (!plus && !mask) { g.moveTo(x + 1.1, y); g.arc(x, y, 1.1, 0, 6.283); back.push({ x, y, len: 0 }); continue; }
        const u = 0.3 + Math.random() * 0.7;
        glyph.push({ hx: x, hy: y, x, y, vx: 0, vy: 0, plus, mask, delay: 0, lit: plus ? (first ? 0 : 1) : inDigit({ mask }, count.digit), len: 0, wd: 0,
          u, p1: Math.random() * 6.283, p2: Math.random() * 6.283, p3: Math.random() * 6.283, w1: 0.25 + Math.random() * 0.35, w2: 0.5 + Math.random() * 0.5 });
        sx += x; sy += y;
        if (plus) { if (x < px0) px0 = x; if (x > px1) px1 = x; }
      }
    }
    g.fill();
    C.x = sx / glyph.length; C.y = sy / glyph.length;
    if (first) {
      // Intro: the plus sweeps in from the left, each dot later the further right it sits
      for (const d of glyph) if (d.plus) { d.delay = ((d.hx - px0) / Math.max(1, px1 - px0)) * PLUS_SWEEP; d.x = d.hx - PLUS_SLIDE; }
      intro.t0 = performance.now();
      count.next = intro.t0 + COUNT_AT; // then the number counts 0 → 3
      stray.hideUntil = intro.t0 + 2600; // the stray dot turns up once the +3 has landed
    }
    built = true;
    wake();
  }

  /* ---- switching animation ---- */
  function setMode(next, ox, oy) {
    if (next === mode) return;
    mode = next;
    swarmT0 = barsT0 = performance.now();
    ripples.push({ x: ox ?? C.x, y: oy ?? C.y, r: 0, power: 5 });
    wake();
  }
  const nextMode = (ox, oy) => setMode(MODES[(MODES.indexOf(mode) + 1) % MODES.length], ox, oy);

  function countUp(delay) {
    if (reduce) return;
    setDigit(0);
    count.next = performance.now() + delay;
  }
  function setDigit(n) {
    const prev = count.digit; count.digit = n;
    if (prev === n) return;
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

    const g = mode === 'swarm' ? gather(now) : 1;
    const R = W < 700 ? 90 : 150, R2 = R * R;
    // grid and bars: the nudge is capped, so the cursor bends the +3 like a lens and never opens a hole. swarm: a loose cloud scatters.
    const push = mode === 'swarm' ? 12 + 70 * (1 - g) : (W < 700 ? 8 : 12);
    const k = mode === 'swarm' ? 0.03 + 0.03 * g : 0.06, damp = mode === 'swarm' ? 0.9 - 0.06 * g : 0.84;

    for (const d of glyph) {
      const waiting = d.plus && now < intro.t0 + d.delay; // plus dot whose turn hasn't come yet
      const digit = mode === 'swarm' && !count.next ? 3 : count.digit;
      const target = d.plus ? (waiting ? 0 : 1) : inDigit(d, digit);
      d.lit += (target - d.lit) * (d.plus ? 0.12 : 0.3);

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

      // bars: a slow diagonal wave takes each dot from a dot, to a stripe, to nearly solid
      let len = 0, wd = 0;
      if (mode === 'bars') {
        const p = smooth(0.5 + 0.62 * Math.sin((now - barsT0) / 1000 * 0.9 - (d.hx * 0.0045 + d.hy * 0.003) - 1.2));
        len = p * gap * 1.02; wd = p * (rowH * 0.86 - glyphR * 2);
      }
      d.len += (len - d.len) * 0.14; d.wd += (wd - d.wd) * 0.14;
    }

    // background dots stay in place; in bars they lean into short strokes near the pointer, in swarm the grid dims
    backA += ((mode === 'swarm' ? 0.28 : 1) - backA) * 0.08;
    if (mode === 'bars' || backBusy) {
      backBusy = false;
      const on = mode === 'bars' && pointer.active;
      for (const b of back) {
        let len = 0;
        if (on) { const q = (b.x - pointer.x) ** 2 + (b.y - pointer.y) ** 2; if (q < R2 * 2.2) len = smooth(1 - Math.sqrt(q) / (R * 1.5)) * gap * 0.9; }
        if (len || b.len) { b.len += (len - b.len) * 0.16; if (b.len < 0.05) b.len = 0; else backBusy = true; }
      }
    }
    for (let i = ripples.length - 1; i >= 0; i--) { const rp = ripples[i]; rp.r += 14; rp.power *= 0.965; if (rp.power < 0.1) ripples.splice(i, 1); }

    // the stray dot: a slow wander that shies away from the pointer, but not fast enough to escape
    const s = t * 0.5 + stray.seed;
    const bx = W * (0.5 + 0.40 * Math.sin(s * 0.31) * Math.cos(s * 0.07)), by = H * (0.5 + 0.27 * Math.sin(s * 0.43 + 1.7));
    let fx = 0, fy = 0;
    if (pointer.active) { const dx = bx + stray.fx - pointer.x, dy = by + stray.fy - pointer.y, dist = Math.hypot(dx, dy) || 1; if (dist < 130) { const f = smooth(1 - dist / 130) * 60; fx = (dx / dist) * f; fy = (dy / dist) * f; } }
    stray.fx += (fx - stray.fx) * 0.05; stray.fy += (fy - stray.fy) * 0.05;
    stray.x = Math.max(16, Math.min(W - 16, bx + stray.fx)); stray.y = Math.max(90, Math.min(H - 16, by + stray.fy));
    stray.a += ((now > stray.hideUntil ? 1 : 0) - stray.a) * 0.08;
  }

  // the direction the bars lean: along the grid's own diagonal, up and to the right
  const BX = 0.5, BY = -Math.sqrt(3) / 2;

  function draw(now) {
    ctx.clearRect(0, 0, W, H);
    const R = W < 700 ? 90 : 150;

    // background
    if (bg) { ctx.globalAlpha = backA; ctx.drawImage(bg, 0, 0, W, H); ctx.globalAlpha = 1; }
    if (backBusy) {
      ctx.strokeStyle = FAINT; ctx.lineCap = 'round'; ctx.lineWidth = 2.2; ctx.beginPath();
      for (const b of back) if (b.len > 0.4) { const h = b.len / 2; ctx.moveTo(b.x - BX * h, b.y - BY * h); ctx.lineTo(b.x + BX * h, b.y + BY * h); }
      ctx.stroke();
    }

    // the +3
    const g = mode === 'swarm' ? gather(now) : 1, loose = mode === 'swarm' ? 1 - g : 0;
    ctx.lineCap = 'round';
    for (const d of glyph) {
      const a = d.lit;
      if (a < 0.03) { // an unlit dot is just part of the grid
        if (!d.plus) { ctx.globalAlpha = backA; ctx.fillStyle = FAINT; ctx.beginPath(); ctx.arc(d.x, d.y, 1.1, 0, 6.283); ctx.fill(); }
        continue;
      }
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

    // the stray dot, with a slow ring so it reads as something to catch
    if (stray.a > 0.02) {
      const pulse = (now / 1600) % 1;
      ctx.strokeStyle = ACCENT; ctx.lineWidth = 1.2; ctx.globalAlpha = stray.a * (1 - pulse) * 0.7;
      ctx.beginPath(); ctx.arc(stray.x, stray.y, 6 + pulse * 18, 0, 6.283); ctx.stroke();
      ctx.globalAlpha = stray.a; ctx.fillStyle = ACCENT;
      ctx.beginPath(); ctx.arc(stray.x, stray.y, 4.6, 0, 6.283); ctx.fill();
      ctx.globalAlpha = 1;
    }
  }

  function loop(now) {
    if (!running) return;
    step(now); draw(now);
    requestAnimationFrame(loop);
  }
  function start() { if (reduce || running || !visible || document.hidden || !built) return; running = true; requestAnimationFrame(loop); }
  function stop() { running = false; }
  function wake() { if (reduce) draw(performance.now()); else start(); }

  const local = e => { const r = field.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
  const nearStray = (p, touch) => stray.a > 0.5 && Math.hypot(p.x - stray.x, p.y - stray.y) < (touch ? 44 : 30);
  const caught = (x, y) => { stray.hideUntil = performance.now() + 1100; stray.seed += 7 + Math.random() * 20; stray.a = 0; nextMode(x, y); };
  field.addEventListener('pointermove', e => {
    const p = local(e); pointer.x = p.x; pointer.y = p.y; pointer.active = true;
    field.style.cursor = nearStray(p) ? 'pointer' : '';
  });
  field.addEventListener('pointerleave', () => { pointer.active = false; });
  field.addEventListener('pointerup', e => { if (e.pointerType === 'touch') pointer.active = false; });
  field.addEventListener('pointerdown', e => {
    if (reduce || e.target.closest('a, button')) return;
    const p = local(e); pointer.x = p.x; pointer.y = p.y; pointer.active = true;
    if (nearStray(p, e.pointerType === 'touch')) { caught(p.x, p.y); return; }
    ripples.push({ x: p.x, y: p.y, r: 0, power: 2.2 });
    countUp(STEP_MS); // count 0 → 3 again
    if (mode === 'swarm') swarmT0 = performance.now() - 3200; // and pull a loose swarm together
  });
  // the keyboard's way to catch the dot
  if (swap) swap.addEventListener('click', () => { if (reduce) return; caught(stray.x, stray.y); });

  new IntersectionObserver(([en]) => { visible = en.isIntersecting; visible ? start() : stop(); }).observe(field);
  document.addEventListener('visibilitychange', () => (document.hidden ? stop() : start()));
  let resizeTimer;
  addEventListener('resize', () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(build, 150); });

  window.__hero = { get state() { return { mode, running, glyph: glyph.length, digit: count.digit, stray: { x: Math.round(stray.x), y: Math.round(stray.y), a: +stray.a.toFixed(2) } }; } };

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
