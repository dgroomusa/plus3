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

/* Mosaic: a new order on every visit. Without JavaScript the tiles keep the order in the page. */
document.querySelectorAll('[data-shuffle]').forEach(el => {
  const tiles = [...el.children];
  for (let i = tiles.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [tiles[i], tiles[j]] = [tiles[j], tiles[i]]; }
  el.append(...tiles);
});
