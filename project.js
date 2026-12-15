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
