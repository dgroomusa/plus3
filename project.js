/* Project pages. Description: five lines at most, with "More +" when there is more to read.
   Without JavaScript the full text simply shows. */
(() => {
  const text = document.querySelector('.pi-text'), more = document.querySelector('.more');
  if (!text || !more) return;
  text.classList.add('clamp');
  const check = () => { if (more.getAttribute('aria-expanded') !== 'true') more.hidden = text.scrollHeight <= text.clientHeight + 1; };
  check(); addEventListener('resize', check);
  if (document.fonts) document.fonts.ready.then(check);
  more.addEventListener('click', () => {
    const open = more.getAttribute('aria-expanded') !== 'true';
    more.setAttribute('aria-expanded', open);
    text.classList.toggle('clamp', !open);
    more.textContent = open ? 'Less \u2212' : 'More +';
  });
})();

/* Mosaic: a new order on every visit, with the colour tiles kept apart: never side by side or stacked, and
   not corner to corner either when the grid has room for that. Without JavaScript the tiles keep the order in the page. */
document.querySelectorAll('[data-shuffle]').forEach(el => {
  const tiles = [...el.children], marks = tiles.filter(t => t.classList.contains('mark'));
  const apart = corners => {
    const r = marks.map(m => m.getBoundingClientRect());
    return r.every((a, i) => r.every((b, j) => {
      if (j <= i) return true;
      const dx = Math.round(Math.abs(a.left - b.left) / a.width), dy = Math.round(Math.abs(a.top - b.top) / a.height);
      return corners ? dx > 1 || dy > 1 : dx + dy > 1;
    }));
  };
  for (let tries = 0; tries < 240; tries++) {
    for (let i = tiles.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [tiles[i], tiles[j]] = [tiles[j], tiles[i]]; }
    el.append(...tiles);
    if (apart(tries < 120)) break;
  }
});

// colour palette: click a colour to copy its hex code
document.querySelectorAll('.palette-bars i[data-hex]').forEach(function (bar) {
  bar.title = 'Copy ' + bar.dataset.hex;
  bar.addEventListener('click', function () {
    if (!navigator.clipboard) return;
    navigator.clipboard.writeText(bar.dataset.hex).then(function () {
      bar.classList.add('copied');
      setTimeout(function () { bar.classList.remove('copied'); }, 1100);
    }, function () {});
  });
});

// logo stage: clicking a colour chip keeps that colour on
document.querySelectorAll('.lstage-chips button').forEach(function (chip) {
  chip.addEventListener('click', function () { chip.closest('.lstage').dataset.pick = chip.dataset.pick; });
});

/* Strip: a row of small pictures. Selecting one opens it large in a pop-up viewer with previous and next;
   arrow keys and swiping move between pictures, Escape or a click outside the picture closes it. */
document.querySelectorAll('[data-lightbox]').forEach(function (strip) {
  var items = [].slice.call(strip.querySelectorAll('button[data-full]'));
  if (!items.length || !window.HTMLDialogElement) return;
  var dlg = document.createElement('dialog');
  dlg.className = 'lightbox';
  dlg.setAttribute('aria-label', 'Image viewer');
  dlg.innerHTML = '<div class="lb-top"><span class="label lb-count"></span><button type="button" class="lb-close">Close</button></div>' +
    '<div class="lb-stage"><img alt=""></div>' +
    '<div class="lb-bottom"><p class="lb-cap"></p><div class="lb-nav"><button type="button" class="lb-prev">\u2190 Previous</button><button type="button" class="lb-next">Next \u2192</button></div></div>';
  document.body.appendChild(dlg);
  var img = dlg.querySelector('img'), cap = dlg.querySelector('.lb-cap'), count = dlg.querySelector('.lb-count'), stage = dlg.querySelector('.lb-stage');
  var at = 0, opener = null;
  var pad = function (n) { return (n < 10 ? '0' : '') + n; };
  function show(i) {
    at = (i + items.length) % items.length;
    var b = items[at];
    img.src = b.dataset.full; img.width = b.dataset.w; img.height = b.dataset.h; img.alt = b.dataset.alt;
    cap.textContent = b.dataset.alt;
    count.innerHTML = '<b>' + pad(at + 1) + '</b> / ' + pad(items.length);
    var n = items[(at + 1) % items.length]; new Image().src = n.dataset.full; // have the next one ready
  }
  items.forEach(function (b, i) { b.addEventListener('click', function () { opener = b; show(i); dlg.showModal(); }); });
  dlg.querySelector('.lb-close').addEventListener('click', function () { dlg.close(); });
  dlg.querySelector('.lb-prev').addEventListener('click', function () { show(at - 1); });
  dlg.querySelector('.lb-next').addEventListener('click', function () { show(at + 1); });
  stage.addEventListener('click', function (e) { if (e.target !== img) dlg.close(); });
  dlg.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowRight') { e.preventDefault(); show(at + 1); }
    if (e.key === 'ArrowLeft') { e.preventDefault(); show(at - 1); }
  });
  var x0 = null;
  stage.addEventListener('pointerdown', function (e) { x0 = e.clientX; });
  stage.addEventListener('pointerup', function (e) { if (x0 === null) return; var dx = e.clientX - x0; x0 = null; if (Math.abs(dx) > 50) show(at + (dx < 0 ? 1 : -1)); });
  dlg.addEventListener('close', function () { if (opener) { opener.focus(); items[at].scrollIntoView({ block: 'nearest', inline: 'nearest' }); } });
});
