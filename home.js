/* +3 home page
   1. Dot field: a hexagonal grid of dots across the hero. Dots inside the "+3" glyph are
      bright (the plus in yellow); the rest are faint. The pointer pushes dots away and they
      spring home; a click sends a ripple. Size and colour ease with distance, so nothing flickers. With reduced motion the field is drawn once, still.
   2. Featured carousel: three slides, auto-advance every 7 s, paused on hover/focus. */

(() => {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- 1. Dot field ---------- */
  const canvas = document.getElementById('dots');
  const ctx = canvas.getContext('2d');
  const field = canvas.parentElement;
  const css = getComputedStyle(document.documentElement);
  const INK = css.getPropertyValue('--ink').trim() || '#f2f2ef';
  const ACCENT = css.getPropertyValue('--accent').trim() || '#ffe500';
  const FAINT = '#34342f';

  let W = 0, H = 0, dpr = 1, dots = [], running = false, visible = true;
  const pointer = { x: -9999, y: -9999, active: false };
  const ripples = [];
  let t0 = performance.now();

  function glyphMasks(w, h) {
    // Draw "+" and "3" on offscreen canvases so each dot can ask "am I inside a glyph?"
    const size = Math.min(w * (w < 700 ? 0.78 : 0.56), h * 0.82);
    const make = () => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c.getContext('2d'); };
    const plus = make(), three = make();
    const font = `600 ${size}px Geist, "Helvetica Neue", Arial, sans-serif`;
    plus.font = three.font = font;
    plus.textBaseline = three.textBaseline = 'middle';
    const wPlus = plus.measureText('+').width, wThree = plus.measureText('3').width;
    const total = wPlus + wThree * 0.98;
    // Swiss: hang the glyph off the right of the grid on wide screens, centre it on phones
    const x0 = w < 700 ? (w - total) / 2 : w - total - w * 0.04;
    const y = h * (w < 700 ? 0.40 : 0.47);
    plus.fillText('+', x0, y);
    three.fillText('3', x0 + wPlus * 0.98, y);
    return [plus.getImageData(0, 0, w, h).data, three.getImageData(0, 0, w, h).data];
  }

  function build() {
    const r = field.getBoundingClientRect();
    W = Math.round(r.width); H = Math.round(r.height);
    dpr = Math.min(devicePixelRatio || 1, 2);
    canvas.width = W * dpr; canvas.height = H * dpr;
    canvas.style.width = W + 'px'; canvas.style.height = H + 'px';
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const gap = W < 700 ? 13 : W < 1200 ? 16 : 18;
    const rowH = gap * Math.sqrt(3) / 2;
    const [mPlus, mThree] = glyphMasks(W, H);
    const old = dots; dots = [];
    let row = 0;
    for (let y = gap / 2; y < H; y += rowH, row++) {
      for (let x = (row % 2 ? gap / 2 : 0) + gap / 2; x < W; x += gap) {
        const i = ((y | 0) * W + (x | 0)) * 4 + 3;
        const kind = mPlus[i] > 128 ? 2 : mThree[i] > 128 ? 1 : 0; // 2 plus, 1 three, 0 field
        const start = reduce || old.length ? { x, y } : scatter(x, y);
        dots.push({ hx: x, hy: y, x: start.x, y: start.y, vx: 0, vy: 0, kind, seed: Math.random() * 6.28 });
      }
    }
    if (reduce) draw(performance.now());
  }

  function scatter(x, y) {
    // Intro: dots fly in from a loose cloud around the centre
    const a = Math.random() * Math.PI * 2, d = Math.random() * Math.max(W, H) * 0.7;
    return { x: W / 2 + Math.cos(a) * d, y: H / 2 + Math.sin(a) * d };
  }

  function step(now) {
    const t = (now - t0) / 1000;
    const R = W < 700 ? 90 : 150;
    const R2 = R * R;
    for (const d of dots) {
      // spring towards home
      let ax = (d.hx - d.x) * 0.06, ay = (d.hy - d.y) * 0.06;
      if (pointer.active) {
        const dx = d.x - pointer.x, dy = d.y - pointer.y, q = dx * dx + dy * dy;
        if (q < R2 && q > 0.01) {
          const dist = Math.sqrt(q), f = (1 - dist / R) ** 2 * 9;
          ax += (dx / dist) * f; ay += (dy / dist) * f;
        }
      }
      for (const rp of ripples) {
        const dx = d.hx - rp.x, dy = d.hy - rp.y, dist = Math.hypot(dx, dy) || 1;
        const band = Math.abs(dist - rp.r);
        if (band < 40) { const f = (1 - band / 40) * rp.power; ax += (dx / dist) * f; ay += (dy / dist) * f; }
      }
      d.vx = (d.vx + ax) * 0.84; d.vy = (d.vy + ay) * 0.84;
      d.x += d.vx; d.y += d.vy;
      if (Math.abs(d.vx) < 0.01 && Math.abs(d.vy) < 0.01 && Math.abs(d.hx - d.x) < 0.05 && Math.abs(d.hy - d.y) < 0.05) { d.x = d.hx; d.y = d.hy; d.vx = d.vy = 0; }
    }
    for (let i = ripples.length - 1; i >= 0; i--) {
      const rp = ripples[i]; rp.r += 14; rp.power *= 0.965;
      if (rp.power < 0.1) ripples.splice(i, 1);
    }
  }

  const smooth = x => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));

  function draw() {
    ctx.clearRect(0, 0, W, H);
    const R = W < 700 ? 90 : 150;
    const glyphR = W < 700 ? 2.1 : 2.6;
    // Batch dots by colour and brightness level so the canvas changes fill only a few times a frame.
    // Everything eases with distance from the pointer (no hard edges), so nothing pops on or off.
    const LEVELS = 8;
    const buckets = { plus: [], three: [], field: Array.from({ length: LEVELS + 1 }, () => []) };
    for (const d of dots) {
      const near = pointer.active ? smooth(1 - Math.hypot(d.x - pointer.x, d.y - pointer.y) / R) : 0;
      if (d.kind === 2) buckets.plus.push(d.x, d.y, glyphR + near * 1.4);
      else if (d.kind === 1) buckets.three.push(d.x, d.y, glyphR + near * 1.4);
      else { const lv = Math.round(near * LEVELS); buckets.field[lv].push(d.x, d.y, 1.1 + near * 1.3); }
    }
    const paint = (arr, style, alpha = 1) => {
      if (!arr.length) return;
      ctx.fillStyle = style; ctx.globalAlpha = alpha; ctx.beginPath();
      for (let i = 0; i < arr.length; i += 3) { ctx.moveTo(arr[i] + arr[i + 2], arr[i + 1]); ctx.arc(arr[i], arr[i + 1], arr[i + 2], 0, Math.PI * 2); }
      ctx.fill();
    };
    paint(buckets.field[0], FAINT);
    for (let lv = 1; lv <= LEVELS; lv++) {
      // faint dots warm towards yellow as the pointer gets close
      paint(buckets.field[lv], FAINT);
      paint(buckets.field[lv], ACCENT, (lv / LEVELS) * 0.75);
    }
    paint(buckets.three, INK);
    paint(buckets.plus, ACCENT);
    ctx.globalAlpha = 1;
  }

  function loop(now) {
    if (!running) return;
    step(now); draw();
    requestAnimationFrame(loop);
  }
  function start() { if (reduce || running || !visible || document.hidden) return; running = true; requestAnimationFrame(loop); }
  function stop() { running = false; }

  const local = e => { const r = canvas.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
  field.addEventListener('pointermove', e => { const p = local(e); pointer.x = p.x; pointer.y = p.y; pointer.active = true; });
  field.addEventListener('pointerleave', () => { pointer.active = false; });
  field.addEventListener('pointerdown', e => {
    if (e.target.closest('a, button')) return;
    const p = local(e); ripples.push({ x: p.x, y: p.y, r: 0, power: 7 });
  });

  new IntersectionObserver(([en]) => { visible = en.isIntersecting; visible ? start() : stop(); }).observe(field);
  document.addEventListener('visibilitychange', () => (document.hidden ? stop() : start()));
  let resizeTimer;
  addEventListener('resize', () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(() => { build(); if (reduce) draw(); }, 150); });

  // Wait for Geist so the glyph mask uses the real letterforms
  (document.fonts ? document.fonts.load('600 200px Geist').catch(() => {}) : Promise.resolve())
    .then(() => { build(); reduce ? draw() : start(); });

  /* ---------- 2. Featured carousel ---------- */
  const tabs = [...document.querySelectorAll('.feature-tabs [role=tab]')];
  const slides = [...document.querySelectorAll('.slide')];
  const featured = document.getElementById('featured');
  const DURATION = 7000;
  let current = 0, timer = null, inView = false;

  function show(i, focus) {
    current = (i + slides.length) % slides.length;
    tabs.forEach((t, k) => {
      const on = k === current;
      t.setAttribute('aria-selected', on);
      t.tabIndex = on ? 0 : -1;
      t.classList.remove('is-running');
      if (on) { void t.offsetWidth; if (!reduce && inView && !featured.matches(':hover, :focus-within')) t.classList.add('is-running'); }
    });
    slides.forEach((s, k) => { const on = k === current; s.hidden = !on; s.classList.toggle('is-active', on); });
    if (focus) tabs[current].focus();
    schedule();
  }
  function schedule() {
    clearTimeout(timer);
    if (reduce || !inView || featured.matches(':hover, :focus-within')) return;
    timer = setTimeout(() => show(current + 1), DURATION);
  }
  function pause() { clearTimeout(timer); tabs[current].classList.remove('is-running'); tabs[current].classList.add('is-paused'); }
  function resume() { tabs[current].classList.remove('is-paused'); show(current); }

  tabs.forEach((t, k) => {
    t.addEventListener('click', () => show(k));
    t.addEventListener('keydown', e => {
      if (e.key === 'ArrowRight') { e.preventDefault(); show(current + 1, true); }
      if (e.key === 'ArrowLeft') { e.preventDefault(); show(current - 1, true); }
    });
  });
  featured.addEventListener('mouseenter', pause);
  featured.addEventListener('mouseleave', () => { if (!featured.matches(':focus-within')) resume(); });
  featured.addEventListener('focusin', pause);
  featured.addEventListener('focusout', e => { if (!featured.contains(e.relatedTarget) && !featured.matches(':hover')) resume(); });

  // Only rotate while the carousel is on screen, so nobody misses the first slide
  new IntersectionObserver(([en]) => {
    const was = inView; inView = en.isIntersecting;
    if (inView && !was) show(current); else if (!inView) { clearTimeout(timer); tabs[current].classList.remove('is-running'); }
  }, { threshold: 0.35 }).observe(featured);

  show(0);
})();
