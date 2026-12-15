/* Back to top: a round button bottom-right whose ring fills as the page is read.
   Shows once you are past most of the first screen. Added by script, so without JavaScript it is simply absent. */
(() => {
  const b = document.createElement('button');
  b.className = 'totop'; b.type = 'button'; b.setAttribute('aria-label', 'Back to top');
  b.innerHTML = '<svg viewBox="0 0 52 52" aria-hidden="true"><circle class="track" cx="26" cy="26" r="23.5"/><circle class="bar" cx="26" cy="26" r="23.5"/></svg>' +
    '<svg class="arrow" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 15V3M3.5 8.5L9 3l5.5 5.5"/></svg>';
  document.body.appendChild(b);
  const bar = b.querySelector('.bar'), C = 2 * Math.PI * 23.5;
  bar.style.strokeDasharray = C;
  const nav = document.querySelector('.nav');
  const onScroll = () => {
    if (nav) nav.classList.toggle('at-top', scrollY < 8);   // sticky menu: clear at the top, backed once scrolled
    const max = document.documentElement.scrollHeight - innerHeight, p = max > 0 ? Math.min(1, scrollY / max) : 0;
    bar.style.strokeDashoffset = C * (1 - p);
    const show = scrollY > innerHeight * 0.6;
    b.classList.toggle('show', show); b.tabIndex = show ? 0 : -1;
  };
  addEventListener('scroll', onScroll, { passive: true }); addEventListener('resize', onScroll); onScroll();
  b.addEventListener('click', () => scrollTo({ top: 0, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }));
})();
