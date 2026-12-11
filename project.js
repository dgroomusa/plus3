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
