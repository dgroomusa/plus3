/* +3 hero lab: a tryout page, not linked from the site.
   Three animations for the dot field and three ways to switch between them.

   Animations
     grid   the current hero: a hexagonal grid, the +3 switched on, the pointer bends it like a lens.
     swarm  the +3 dots leave the grid, drift as a loose cloud, gather into +3, hold, and loosen again.
     bars   every dot can stretch into a diagonal bar; a slow wave runs the +3 from dots to stripes to solid.

   Switches (pick one in the bar at the bottom)
     hold   press and hold: the field trembles, then breaks into the next animation.
     dot    one yellow dot has escaped and wanders; catch it to switch.
     plus   press the + of the +3; it spins and the field follows.

   A plain click still sends a ripple and counts 0 → 3. With reduced motion the page shows a still +3. */

(() => {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const canvas = document.getElementById('dots');
  const ctx = canvas.getContext('2d');
  const field = canvas.parentElement;
  const hint = document.getElementById('hint');
  const css = getComputedStyle(document.documentElement);
  const INK = css.getPropertyValue('--ink').trim() || '#f2f2ef';
  const ACCENT = css.getPropertyValue('--accent').trim() || '#ffe500';
  const FAINT = '#34342f';
  const DIGITS = ['0', '1', '2', '3'];
  const MODES = ['grid', 'swarm', 'bars'];
  const HINTS = { hold: 'Hold to shake it loose', dot: 'Catch the yellow dot', plus: 'Press the plus' };
  const STEP_MS = 260;

  let W = 0, H = 0, gap = 18, rowH = 16, glyphR = 2.6;
  let glyph = [], back = [];                 // +3 dots (they move) and background dots (they stay put)
  let mode = 'grid', sw = 'dot';
  let running = false, visible = true;
  let swarmT0 = 0, barsT0 = 0;
  const C = { x: 0, y: 0 };                  // centre of the +3
  const plusBox = { x0: 0, y0: 0, x1: 0, y1: 0, cx: 0, cy: 0 };
  const pointer = { x: -9999, y: -9999, active: false };
  const ripples = [];
  const count = { digit: 3, next: 0 };
  const hold = { on: false, t0: 0, s: 0, fired: false };
  const spin = { t0: 0 };                    // the plus turning
  const stray = { x: 0, y: 0, fx: 0, fy: 0, seed: Math.random() * 100, hideUntil: 0, a: 0 };

  const smooth = x => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));
  const inDigit = (d, n) => (n >= 0 ? (d.mask >> n) & 1 : 0);

  function glyphMasks(w, h) {
    const size = Math.min(w * (w < 700 ? 0.78 : 0.56), h * 0.75);
    const make = () => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c.getContext('2d', { willReadFrequently: true }); };
    const font = `600 ${size}px Geist, "Helvetica Neue", Arial, sans-serif`;
    const probe = make(); probe.font = font;
    const wPlus = probe.measureText('+').width, wThree = probe.measureText('3').width;
    const total = wPlus + wThree * 0.98;
    const x0 = w < 700 ? (w - total) / 2 : w - total - w * 0.04;
    const y = h * (w < 700 ? 0.40 : 0.47);
    const xd = x0 + wPlus * 0.98;
    const draw = (ch, x) => { const g = make(); g.font = font; g.textBaseline = 'middle'; g.fillText(ch, x, y); return g.getImageData(0, 0, w, h).data; };
    return { plus: draw('+', x0), digits: DIGITS.map(ch => draw(ch, xd + (wThree - probe.measureText(ch).width) / 2)) };
  }

  function build() {
    const r = field.getBoundingClientRect();
    W = Math.round(r.width); H = Math.round(r.height);
    const dpr = Math.min(devicePixelRatio || 1, 2);
    const scale = Math.min(dpr, Math.sqrt(4e6 / (W * H)));
    canvas.width = Math.round(W * scale); canvas.height = Math.round(H * scale);
    ctx.setTransform(scale, 0, 0, scale, 0, 0);

    gap = W < 700 ? 13 : W < 1200 ? 16 : 18;
    rowH = gap * Math.sqrt(3) / 2;
    glyphR = W < 700 ? 2.1 : 2.6;
    const m = glyphMasks(W, H);
    glyph = []; back = [];
    let row = 0, sx = 0, sy = 0;
    plusBox.x0 = plusBox.y0 = Infinity; plusBox.x1 = plusBox.y1 = 0;
    for (let y = gap / 2; y < H; y += rowH, row++) {
      for (let x = (row % 2 ? gap / 2 : 0) + gap / 2; x < W; x += gap) {
        const i = ((y | 0) * W + (x | 0)) * 4 + 3;
        const plus = m.plus[i] > 128;
        let mask = 0;
        if (!plus) m.digits.forEach((dm, k) => { if (dm[i] > 128) mask |= 1 << k; });
        if (!plus && !mask) { back.push({ x, y, len: 0, a: 1 }); continue; }
        const u = 0.3 + Math.random() * 0.7;
        glyph.push({ hx: x, hy: y, x, y, vx: 0, vy: 0, plus, mask, lit: plus ? 1 : inDigit({ mask }, count.digit), len: 0, wd: 0,
          u, p1: Math.random() * 6.283, p2: Math.random() * 6.283, p3: Math.random() * 6.283, w1: 0.25 + Math.random() * 0.35, w2: 0.5 + Math.random() * 0.5 });
        sx += x; sy += y;
        if (plus) { plusBox.x0 = Math.min(plusBox.x0, x); plusBox.x1 = Math.max(plusBox.x1, x); plusBox.y0 = Math.min(plusBox.y0, y); plusBox.y1 = Math.max(plusBox.y1, y); }
      }
    }
    C.x = sx / glyph.length; C.y = sy / glyph.length;
    plusBox.cx = (plusBox.x0 + plusBox.x1) / 2; plusBox.cy = (plusBox.y0 + plusBox.y1) / 2;
    wake();
  }

  /* ---- switching ---- */
  function setMode(next, ox, oy) {
    if (next === mode) return;
    mode = next;
    const now = performance.now();
    swarmT0 = barsT0 = now;
    ripples.push({ x: ox ?? C.x, y: oy ?? C.y, r: 0, power: 5 });
    document.querySelectorAll('[data-mode]').forEach(b => b.setAttribute('aria-pressed', b.dataset.mode === mode));
    wake();
  }
  const nextMode = (ox, oy) => setMode(MODES[(MODES.indexOf(mode) + 1) % MODES.length], ox, oy);
  function setSwitch(s) {
    sw = s; hold.on = false; hold.s = 0;
    hint.textContent = HINTS[s] + ' · Click to count';
    document.querySelectorAll('[data-switch]').forEach(b => b.setAttribute('aria-pressed', b.dataset.switch === sw));
    wake();
  }

  function countUp() { if (reduce) return; setDigit(0); count.next = performance.now() + STEP_MS; }
  function setDigit(n) {
    const prev = count.digit; count.digit = n;
    if (prev === n) return;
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

    // press and hold: the tremble builds for a second, then the field breaks into the next animation
    if (hold.on) {
      hold.s = smooth((now - hold.t0 - 180) / 1000);
      if (hold.s >= 1 && !hold.fired) { hold.fired = true; hold.on = false; nextMode(pointer.x, pointer.y); }
    } else hold.s *= 0.85;

    const g = mode === 'swarm' ? gather(now) : 1;
    const R = W < 700 ? 90 : 150, R2 = R * R;
    const push = mode === 'swarm' ? 12 + 70 * (1 - g) : (W < 700 ? 8 : 12);
    const k = mode === 'swarm' ? 0.03 + 0.03 * g : 0.06, damp = mode === 'swarm' ? 0.9 - 0.06 * g : 0.84;
    // the plus turning: a quarter turn that then lets go
    const sp = spin.t0 ? Math.min(1, (now - spin.t0) / 520) : 0;
    const ang = spin.t0 ? smooth(sp) * Math.PI / 2 : 0, ca = Math.cos(ang), sa = Math.sin(ang);
    if (sp >= 1) spin.t0 = 0;

    for (const d of glyph) {
      const target = d.plus ? 1 : (mode === 'swarm' ? inDigit(d, 3) : inDigit(d, count.digit));
      const lit = mode === 'swarm' && !d.plus && count.next ? inDigit(d, count.digit) : target;
      d.lit += (lit - d.lit) * 0.25;

      let hx = d.hx, hy = d.hy;
      if (ang && d.plus) { const dx = hx - plusBox.cx, dy = hy - plusBox.cy; hx = plusBox.cx + dx * ca - dy * sa; hy = plusBox.cy + dx * sa + dy * ca; }
      let tx = hx, ty = hy;
      if (mode === 'swarm' && g < 1) {
        // loose: a wide, shallow band of drifting dots around the middle of the +3
        const ox = W * 0.30 * d.u * (Math.sin(t * d.w1 + d.p1) + 0.45 * Math.sin(t * d.w2 + d.p2));
        const oy = H * 0.13 * d.u * (Math.cos(t * d.w1 * 1.3 + d.p3) + 0.4 * Math.sin(t * d.w2 * 0.7 + d.p1));
        tx = hx * g + (C.x + ox) * (1 - g); ty = hy * g + (C.y + oy) * (1 - g);
      }
      if (pointer.active) {
        const dx = (mode === 'swarm' ? d.x : hx) - pointer.x, dy = (mode === 'swarm' ? d.y : hy) - pointer.y, q = dx * dx + dy * dy;
        if (q < R2 && q > 0.01) { const dist = Math.sqrt(q), f = smooth(1 - dist / R) * push; tx += (dx / dist) * f; ty += (dy / dist) * f; }
      }
      let ax = (tx - d.x) * k, ay = (ty - d.y) * k;
      for (const rp of ripples) {
        const dx = d.x - rp.x, dy = d.y - rp.y, dist = Math.hypot(dx, dy) || 1, band = Math.abs(dist - rp.r);
        if (band < 50) { const f = (1 - band / 50) * rp.power; ax += (dx / dist) * f; ay += (dy / dist) * f; }
      }
      if (hold.s > 0.01) { ax += (Math.random() - 0.5) * hold.s * 3.2; ay += (Math.random() - 0.5) * hold.s * 3.2; }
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

    // background dots stay in place; in bars they lean into short strokes near the pointer, in swarm they dim
    const aBack = mode === 'swarm' ? 0.28 : 1;
    for (const b of back) {
      let len = 0;
      if (mode === 'bars' && pointer.active) { const q = (b.x - pointer.x) ** 2 + (b.y - pointer.y) ** 2; if (q < R2 * 2.2) len = smooth(1 - Math.sqrt(q) / (R * 1.5)) * gap * 0.9; }
      b.len += (len - b.len) * 0.16; b.a += (aBack - b.a) * 0.08;
    }
    for (let i = ripples.length - 1; i >= 0; i--) { const rp = ripples[i]; rp.r += 14; rp.power *= 0.965; if (rp.power < 0.1) ripples.splice(i, 1); }

    // the stray dot: a slow wander that shies away from the pointer, but not fast enough to escape
    if (sw === 'dot') {
      const s = t * 0.5 + stray.seed;
      const bx = W * (0.5 + 0.40 * Math.sin(s * 0.31) * Math.cos(s * 0.07)), by = H * (0.55 + 0.30 * Math.sin(s * 0.43 + 1.7));
      let fx = 0, fy = 0;
      if (pointer.active) { const dx = bx + stray.fx - pointer.x, dy = by + stray.fy - pointer.y, dist = Math.hypot(dx, dy) || 1; if (dist < 130) { const f = smooth(1 - dist / 130) * 60; fx = (dx / dist) * f; fy = (dy / dist) * f; } }
      stray.fx += (fx - stray.fx) * 0.05; stray.fy += (fy - stray.fy) * 0.05;
      stray.x = Math.max(16, Math.min(W - 16, bx + stray.fx)); stray.y = Math.max(80, Math.min(H - 16, by + stray.fy));
      stray.a += ((now > stray.hideUntil ? 1 : 0) - stray.a) * 0.08;
    } else stray.a *= 0.85;
  }

  // the direction the bars lean: along the grid's own diagonal, up and to the right
  const BX = 0.5, BY = -Math.sqrt(3) / 2;

  function draw(now) {
    ctx.clearRect(0, 0, W, H);
    const R = W < 700 ? 90 : 150;
    const j = hold.s * 2.2;

    // background
    ctx.fillStyle = FAINT; ctx.strokeStyle = FAINT; ctx.lineCap = 'round'; ctx.lineWidth = 2.2;
    ctx.globalAlpha = back.length ? back[0].a : 1;
    ctx.beginPath();
    const strokes = [];
    for (const b of back) {
      const x = b.x + (j ? (Math.random() - 0.5) * j : 0), y = b.y + (j ? (Math.random() - 0.5) * j : 0);
      if (b.len > 0.4) strokes.push(x, y, b.len); else { ctx.moveTo(x + 1.1, y); ctx.arc(x, y, 1.1, 0, 6.283); }
    }
    ctx.fill();
    if (strokes.length) {
      ctx.beginPath();
      for (let i = 0; i < strokes.length; i += 3) { const h = strokes[i + 2] / 2; ctx.moveTo(strokes[i] - BX * h, strokes[i + 1] - BY * h); ctx.lineTo(strokes[i] + BX * h, strokes[i + 1] + BY * h); }
      ctx.stroke();
    }
    ctx.globalAlpha = 1;

    // the +3
    const g = mode === 'swarm' ? gather(now) : 1;
    for (const d of glyph) {
      const a = d.plus ? 1 : d.lit;
      if (a < 0.03) { // an unlit digit dot is just part of the grid
        if (mode !== 'swarm') { ctx.fillStyle = FAINT; ctx.beginPath(); ctx.arc(d.x, d.y, 1.1, 0, 6.283); ctx.fill(); }
        continue;
      }
      const n = pointer.active ? smooth(1 - Math.hypot(d.x - pointer.x, d.y - pointer.y) / R) : 0;
      const loose = mode === 'swarm' ? 1 - g : 0;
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
    // press and hold: a ring around the pointer fills as the hold builds
    if (hold.on && hold.s > 0.01) {
      ctx.strokeStyle = ACCENT; ctx.lineWidth = 2; ctx.beginPath();
      ctx.arc(pointer.x, pointer.y, 26, -Math.PI / 2, -Math.PI / 2 + hold.s * 6.283); ctx.stroke();
    }
  }

  function loop(now) {
    if (!running) return;
    step(now); draw(now);
    requestAnimationFrame(loop);
  }
  function start() { if (reduce || running || !visible || document.hidden) return; running = true; requestAnimationFrame(loop); }
  function stop() { running = false; }
  function wake() { if (reduce) draw(performance.now()); else start(); }

  /* ---- pointer ---- */
  const local = e => { const r = field.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
  const nearStray = (p, touch) => sw === 'dot' && stray.a > 0.5 && Math.hypot(p.x - stray.x, p.y - stray.y) < (touch ? 44 : 30);
  const onPlus = p => sw === 'plus' && p.x > plusBox.x0 - 8 && p.x < plusBox.x1 + 8 && p.y > plusBox.y0 - 8 && p.y < plusBox.y1 + 8;
  const ripple = p => { ripples.push({ x: p.x, y: p.y, r: 0, power: 2.2 }); countUp(); if (mode === 'swarm') swarmT0 = performance.now() - 3200; };

  field.addEventListener('pointermove', e => {
    const p = local(e); pointer.x = p.x; pointer.y = p.y; pointer.active = true;
    field.style.cursor = nearStray(p) || onPlus(p) ? 'pointer' : '';
  });
  field.addEventListener('pointerleave', () => { pointer.active = false; hold.on = false; });
  field.addEventListener('pointercancel', () => { hold.on = false; });
  field.addEventListener('pointerdown', e => {
    if (reduce || e.target.closest('a, button')) return;
    const p = local(e); pointer.x = p.x; pointer.y = p.y; pointer.active = true;
    if (nearStray(p, e.pointerType === 'touch')) { stray.hideUntil = performance.now() + 1100; stray.seed += 7 + Math.random() * 20; stray.a = 0; nextMode(p.x, p.y); return; }
    if (onPlus(p)) { spin.t0 = performance.now(); nextMode(plusBox.cx, plusBox.cy); return; }
    if (sw === 'hold') { hold.on = true; hold.fired = false; hold.t0 = performance.now(); return; }
    ripple(p);
  });
  field.addEventListener('pointerup', e => {
    if (sw !== 'hold' || !hold.on) { if (e.pointerType === 'touch') pointer.active = false; return; }
    const quick = performance.now() - hold.t0 < 300;
    hold.on = false;
    if (quick && !hold.fired) ripple(local(e));
    if (e.pointerType === 'touch') pointer.active = false;
  });
  field.addEventListener('contextmenu', e => { if (sw === 'hold') e.preventDefault(); });

  /* ---- the lab bar, and keys: S for the next animation ---- */
  document.querySelectorAll('[data-switch]').forEach(b => b.addEventListener('click', () => setSwitch(b.dataset.switch)));
  document.querySelectorAll('[data-mode]').forEach(b => b.addEventListener('click', () => setMode(b.dataset.mode)));
  addEventListener('keydown', e => { if ((e.key === 's' || e.key === 'S') && !e.metaKey && !e.ctrlKey && !e.target.closest('input, textarea')) nextMode(); });

  new IntersectionObserver(([en]) => { visible = en.isIntersecting; visible ? start() : stop(); }).observe(field);
  document.addEventListener('visibilitychange', () => (document.hidden ? stop() : start()));
  let resizeTimer;
  addEventListener('resize', () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(build, 150); });

  const q = new URLSearchParams(location.search);
  setSwitch(HINTS[q.get('switch')] ? q.get('switch') : 'dot');
  (document.fonts ? document.fonts.load('600 200px Geist').catch(() => {}) : Promise.resolve()).then(() => {
    build();
    if (MODES.includes(q.get('mode'))) setMode(q.get('mode'));
  });
  window.__lab = { get state() { return { mode, sw, glyph: glyph.length, back: back.length, running, stray: { x: Math.round(stray.x), y: Math.round(stray.y), a: +stray.a.toFixed(2) }, plusBox, hold: +hold.s.toFixed(2) }; } };
})();
