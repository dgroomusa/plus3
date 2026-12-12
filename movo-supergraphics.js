// Movo supergraphics, taken from the Movo brand page: two interactive canvases.
// Dots: a field of dots that swell near the pointer; click for an orange bloom with the wordmark.
// Bands: strips that hang and rise; they reach for the pointer and ripple on click.
(() => {
  const here = document.currentScript ? document.currentScript.src : location.href;
  const dotsField = cv => {
    const ctx = cv.getContext('2d');
    const hex = h => [parseInt(h.slice(1,3),16), parseInt(h.slice(3,5),16), parseInt(h.slice(5,7),16)];
    const dots = ['#f6f4ef','#fff1b4','#e8ab46','#fe6c30','#e4737b','#accab2','#67a397'].map(hex); // dot ramp
    const mix = (a, b, t) => [a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t, a[2]+(b[2]-a[2])*t];
    const ramp = (list, v) => { const x = Math.min(Math.max(v, 0), 0.9999) * (list.length - 1); const i = Math.floor(x); return mix(list[i], list[i+1], x - i); };
    const css = c => `rgb(${c[0]|0},${c[1]|0},${c[2]|0})`;
    let W = 0, H = 0, dpr = 1, gap = 32, ox = 0, t0 = performance.now(), running = false, reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const mouse = { x: -1e4, y: -1e4, tx: -1e4, ty: -1e4, on: 0 };   // pointer: dots near it swell and warm up, with a soft lag
    const blooms = [];                                                    // click: a big orange disc with the wordmark, then gone
    const logo = new Image(); logo.src = new URL('images/work/movo/logo-white.svg', here).href;
    const size = () => {
      dpr = Math.min(devicePixelRatio || 1, 2);
      W = cv.clientWidth; H = cv.clientHeight; cv.width = W * dpr; cv.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const pad = 0;
      const cols = matchMedia('(max-width: 820px)').matches ? 4 : 12;
      const cw = (W - 2 * pad - (cols - 1) * 16) / cols;
      gap = Math.max(6, (cw + 16) / 4); ox = pad;                 // four dots per column, first dot on each column line
    };
    const frame = now => {
      const t = (now - t0) / 1000;
      if (W < 1 || H < 1) { if (running && !reduced) requestAnimationFrame(frame); return; }   // hidden canvas: nothing to draw
      ctx.clearRect(0, 0, W, H);                       // transparent: the page's ink and grid lines show through
      // the pointer eases toward where the mouse is, so the ripple lags and settles
      mouse.x += (mouse.tx - mouse.x) * 0.12; mouse.y += (mouse.ty - mouse.y) * 0.12;
      const reach = gap * 7, r0 = gap * 0.46;
      const R = gap * 3;                                                     // bloom radius, about six dots across
      for (const b of blooms) { const a = (now - b.t) / 1000; b.k = a < 0.35 ? Math.sin((a / 0.35) * Math.PI / 2) : Math.max(0, 1 - (a - 0.35) / 0.45); }   // up in 0.35s, straight back down in 0.45s
      for (let j = blooms.length - 1; j >= 0; j--) if (now - blooms[j].t > 900) blooms.splice(j, 1);
      for (let y = gap / 2; y < H; y += gap) {
        for (let x = ox - Math.floor(ox / gap) * gap; x < W; x += gap) {
          const u = x / W, v = y / H;
          const f1 = Math.sin(u * 7.0 + t * 0.55) + Math.sin(v * 5.0 - t * 0.40) + Math.sin((u + v) * 4.0 + t * 0.30);   // size
          const f2 = Math.sin(u * 3.0 - t * 0.22) + Math.sin(v * 4.5 + t * 0.17) + Math.cos((u - v) * 5.0 + t * 0.26);   // colour
          let sz = Math.pow((f1 + 3) / 6, 1.6);             // 0..1, biased small so the field has air
          let hue = (f2 + 3) / 6;
          const dx = x - mouse.x, dy = y - mouse.y, dist = Math.sqrt(dx * dx + dy * dy);
          if (dist < reach) { const k = (1 - dist / reach); const e = k * k * (3 - 2 * k); sz = sz + (1.15 - sz) * e; hue = hue + (0.45 - hue) * e * 0.8; }
          let r = r0 * (0.12 + 0.88 * sz);
          for (const b of blooms) { const bx = x - b.x, by = y - b.y, bd = Math.sqrt(bx * bx + by * by); const edge = R * b.k; if (bd < edge * 1.5) { const q = Math.max(0, 1 - Math.abs(bd - edge) / (R * 0.6)); r *= 1 + 0.8 * q * b.k; if (bd < edge) r *= 0.0; } }
          if (r < 0.3) continue;
          ctx.fillStyle = css(ramp(dots, hue));
          ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
        }
      }
      for (const b of blooms) {
        const rr = R * b.k; if (rr < 1) continue;
        ctx.fillStyle = '#fe6c30'; ctx.beginPath(); ctx.arc(b.x, b.y, rr, 0, Math.PI * 2); ctx.fill();
        if (logo.complete && logo.naturalWidth) { const lw = rr * 1.1, lh = lw * (logo.naturalHeight / logo.naturalWidth); ctx.globalAlpha = Math.min(1, b.k * 1.4); ctx.drawImage(logo, b.x - lw / 2, b.y - lh / 2, lw, lh); ctx.globalAlpha = 1; }
      }
      if (running && !reduced) requestAnimationFrame(frame);
    };
    size(); frame(performance.now());
    new IntersectionObserver(([e]) => { const was = running; running = e.isIntersecting; if (running && !was) requestAnimationFrame(frame); }).observe(cv);
    window.addEventListener('resize', () => { size(); if (!running || reduced) frame(performance.now()); });
    cv.addEventListener('pointermove', e => { const b = cv.getBoundingClientRect(); mouse.tx = e.clientX - b.left; mouse.ty = e.clientY - b.top; if (reduced) frame(performance.now()); });
    cv.addEventListener('pointerleave', () => { mouse.tx = -1e4; mouse.ty = -1e4; });
    cv.addEventListener('pointerdown', e => { const b = cv.getBoundingClientRect(); blooms.push({ x: e.clientX - b.left, y: e.clientY - b.top, t: performance.now(), k: 0 }); if (reduced) frame(performance.now()); });
  };

  // Bands supergraphic: strips on the column rhythm hang from the top and rise from the bottom.
  // Slow waves set their lengths; colours drift through the splash-band palette; the pointer
  // draws nearby bands toward it and parts them sideways.
  const bandsField = cv => {
    const ctx = cv.getContext('2d');
    const hex = h => [parseInt(h.slice(1,3),16), parseInt(h.slice(3,5),16), parseInt(h.slice(5,7),16)];
    const pal = ['#e4737b','#e8ab46','#fff1b4','#b0981e','#accab2','#fe6c30'].map(hex);
    const mix = (a, b, t) => [a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t, a[2]+(b[2]-a[2])*t];
    const cyc = v => { const x = ((v % 1) + 1) % 1 * pal.length; const i = Math.floor(x); return mix(pal[i], pal[(i + 1) % pal.length], x - i); };
    const css = (c, a = 1) => `rgba(${c[0]|0},${c[1]|0},${c[2]|0},${a})`;
    let W = 0, H = 0, dpr = 1, gap = 32, ox = 0, t0 = performance.now(), running = false, reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const mouse = { x: -1e4, y: -1e4, tx: -1e4, ty: -1e4 };
    const ripples = [];                                                   // click: a pluck that travels out along the bands
    const size = () => {
      dpr = Math.min(devicePixelRatio || 1, 2);
      W = cv.clientWidth; H = cv.clientHeight; cv.width = W * dpr; cv.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const pad = 0;
      const cols = matchMedia('(max-width: 820px)').matches ? 4 : 12;
      const cw = (W - 2 * pad - (cols - 1) * 16) / cols;
      gap = Math.max(6, (cw + 16) / 4); ox = pad;
    };
    const frame = now => {
      const t = (now - t0) / 1000;
      if (W < 1 || H < 1) { if (running && !reduced) requestAnimationFrame(frame); return; }   // hidden canvas: nothing to draw
      for (let j = ripples.length - 1; j >= 0; j--) if (now - ripples[j].t > 2600) ripples.splice(j, 1);
      mouse.x += (mouse.tx - mouse.x) * 0.1; mouse.y += (mouse.ty - mouse.y) * 0.1;
      ctx.clearRect(0, 0, W, H);
      const reach = gap * 9, bw = gap - 3;
      let i = 0;
      for (let x = ox - Math.floor(ox / gap) * gap; x < W; x += gap, i++) {
        const u = x / W;
        const dx = x + bw / 2 - mouse.x, dy = Math.max(0, Math.abs(H / 2 - mouse.y) - H / 2);
        const dist = Math.sqrt(dx * dx + dy * dy); const k = dist < reach ? 1 - dist / reach : 0; const e = k * k * (3 - 2 * k);
        const shift = 0;                                                  // no parting: the bands only reach for the pointer
        // top band: hangs down
        const a = Math.sin(u * 9 + t * 0.45) + Math.sin(u * 3.1 - t * 0.27) + Math.sin(u * 17 + t * 0.9) * 0.4;
        let top = H * (0.16 + 0.34 * ((a + 2.4) / 4.8));
        if (mouse.y > top) top += (mouse.y - top) * e * 0.9;
        let pluck = 0;
        for (const rp of ripples) { const age = (now - rp.t) / 1000; const front = age * W * 0.55; const d = Math.abs(x - rp.x); const w = gap * 6; const q = Math.max(0, 1 - Math.abs(d - front) / w); pluck += q * q * Math.max(0, 1 - age / 2.4) * (rp.up ? 1 : -1); }
        top = Math.min(H, Math.max(0, top + pluck * H * 0.28));
        // bottom band: rises up
        const b = Math.sin(u * 7 - t * 0.38 + 1.7) + Math.sin(u * 2.3 + t * 0.21) + Math.cos(u * 13 - t * 0.7) * 0.4;
        let bot = H * (0.16 + 0.34 * ((b + 2.4) / 4.8));
        if (H - mouse.y > bot) bot += ((H - mouse.y) - bot) * e * 0.9;
        bot = Math.min(H, Math.max(0, bot - pluck * H * 0.28));
        const c1 = cyc(i * 0.045 + t * 0.03), c2 = cyc(i * 0.045 + 0.5 - t * 0.025);
        const bx = x + shift;
        ctx.fillStyle = css(c1); ctx.fillRect(bx, 0, bw, top);
        ctx.fillStyle = css(c2); ctx.fillRect(bx, H - bot, bw, bot);
        if (top + bot > H) { ctx.fillStyle = css(mix(c1, c2, 0.5), 0.9); ctx.fillRect(bx, H - bot, bw, top - (H - bot)); }   // overlap blends
      }
      if (running && !reduced) requestAnimationFrame(frame);
    };
    size(); frame(performance.now());
    new IntersectionObserver(([e]) => { const was = running; running = e.isIntersecting; if (running && !was) requestAnimationFrame(frame); }).observe(cv);
    window.addEventListener('resize', () => { size(); if (!running || reduced) frame(performance.now()); });
    cv.addEventListener('pointermove', e => { const b = cv.getBoundingClientRect(); mouse.tx = e.clientX - b.left; mouse.ty = e.clientY - b.top; if (reduced) frame(performance.now()); });
    cv.addEventListener('pointerleave', () => { mouse.tx = -1e4; mouse.ty = -1e4; });
    cv.addEventListener('pointerdown', e => { const b = cv.getBoundingClientRect(); ripples.push({ x: e.clientX - b.left, t: performance.now(), up: (e.clientY - b.top) < H / 2 }); if (reduced) frame(performance.now()); });
  };

  const start = () => document.querySelectorAll('canvas.movo-sg').forEach(cv => (cv.dataset.kind === 'bands' ? bandsField : dotsField)(cv));
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
