// MOND:STUDIO v2 — page transition: a solid baby blue sheet crosses from left to right, behind the header,
// so the navigation (and its sliding tab) stays visible on top. Loaded in <head> without defer.
(() => {
  const root = document.documentElement;
  root.classList.add('mnav'); // dropped again if v2.js never builds the menu
  window.addEventListener('load', () => { if (!document.querySelector('.bar.has-menu')) root.classList.remove('mnav'); });
  if (!Element.prototype.animate) return;
  const KEY = 'mond-transition';
  const ease = 'cubic-bezier(.65, 0, .35, 1)'; // easy ease
  const IN = 460; // matches the 480 ms the tab slide waits in v2.js
  const OUT = 560;
  const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
  const store = (fn) => { try { return fn(sessionStorage); } catch (e) { return null; } };

  const style = document.createElement('style');
  style.textContent = `
    .pt-sheet { position: fixed; top: 0; bottom: 0; left: 0; width: 100vw; z-index: 2147483000; background: #bad6fe; pointer-events: none; }
    .pt .bar .bar__brand img, .pt.menu-open .bar .bar__brand img { filter: none; }
    .pt .bar, .pt .bar.is-gone { opacity: 1 !important; visibility: visible !important; z-index: 2147483001 !important; }
    @media (min-width: 900px) { .pt-top .bar { position: fixed !important; transform: translate3d(0, var(--bar-top, 25px), 0) !important; } }
    .pt .bar .menu-toggle { background: rgba(255, 255, 255, .6); color: #0c0c0d; }
    .pt .page--about .pill, .pt .page--about .bar .bar__contact { background: rgba(212, 212, 212, .35); }
    .pt .page--about .pill__item { color: rgba(12, 12, 13, .5); }
    .pt .page--about .pill__ind { background: #0c0c0d; }
    .pt .page--about .pill__item.is-on { color: #fff; }
    .pt .page--about .bar .bar__contact { color: #0c0c0d; }
    /* no blank frame between pages: the browser holds the old picture until the new header is ready */
    @media (prefers-reduced-motion: no-preference) {
      @view-transition { navigation: auto; }
      ::view-transition-group(root) { animation: none; }
      ::view-transition-old(root) { display: none; }
      ::view-transition-new(root) { animation: none; mix-blend-mode: normal; }
    }
    /* the selected tab is already dark before v2.js has built the sliding indicator */
    .pt .pill:not(.has-ind) .pill__item.is-active { background: #0c0c0d; color: #fff; }
    @media print { .pt-sheet { display: none; } }
  `;
  document.head.appendChild(style);

  let sheet = null;
  let glide = null; // the header's own movement
  const clear = () => {
    if (sheet) sheet.remove();
    sheet = null;
    if (glide) glide.cancel();
    glide = null;
    root.classList.remove('pt', 'pt-top');
  };
  const wide = () => matchMedia('(min-width: 900px)').matches; // on phones the header already sits at the top
  const topOf = (bar) => parseFloat(getComputedStyle(bar).getPropertyValue('--bar-top')) || 25;
  const at = (y) => ({ transform: `translate3d(0, ${y}px, 0)` });
  const make = () => {
    clear();
    sheet = document.createElement('div');
    sheet.className = 'pt-sheet';
    sheet.setAttribute('aria-hidden', 'true');
    root.appendChild(sheet);
    root.classList.add('pt');
    return sheet;
  };

  // arriving: start covered, then carry on to the right
  const saved = store((s) => { const v = s.getItem(KEY); s.removeItem(KEY); return v; });
  const [stamp, dir] = String(saved || '').split('|').map(Number); // dir: 1 = left to right, -1 = right to left
  if (stamp && Date.now() - stamp < 5000 && !calm()) {
    const el = make();
    root.dataset.arriving = '1';
    root.classList.add('pt-top'); // the header stays at the top while the page is covered
    let gone = false;
    const leave = () => {
      if (gone) return;
      gone = true;
      const bar = document.querySelector('.bar');
      root.classList.remove('pt-top');
      if (bar && wide()) { // glide back to wherever this page keeps its header (low over the video on Home)
        const to = bar.getBoundingClientRect().top;
        const from = topOf(bar);
        if (Math.abs(to - from) > 1 && !bar.classList.contains('is-flow')) glide = bar.animate([at(from), at(to)], { duration: OUT, easing: ease });
      }
      el.animate([{ translate: '0 0' }, { translate: `${(dir || 1) * 100}% 0` }], { duration: OUT, easing: ease, fill: 'forwards' }).onfinish = () => { if (sheet === el) clear(); };
    };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => setTimeout(leave, 60), { once: true });
    else leave();
    setTimeout(leave, 2000);
  }

  // the colour follows the tabs: moving to a tab on the left sweeps right to left
  const tabs = () => [...document.querySelectorAll('.bar .pill__item')];
  const direction = (url) => {
    const list = tabs();
    const cur = list.findIndex((t) => t.classList.contains('is-on')) ;
    const from = cur >= 0 ? cur : list.findIndex((t) => t.classList.contains('is-active'));
    const to = list.findIndex((t) => new URL(t.href, location.href).pathname === url.pathname);
    return from >= 0 && to >= 0 && to < from ? -1 : 1;
  };
  let from0 = null; // direction read before v2.js moves the selected tab
  window.addEventListener('click', (e) => {
    const a = e.target.closest && e.target.closest('a[href]');
    from0 = a ? direction(new URL(a.href, location.href)) : null;
  }, true);

  // leaving: the sheet sweeps in, then the next page opens
  window.addEventListener('click', (e) => {
    if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || calm()) return;
    const a = e.target.closest && e.target.closest('a[href]');
    if (!a || a.hasAttribute('download') || (a.target && a.target !== '_self') || a.getAttribute('aria-disabled') === 'true') return;
    const url = new URL(a.href, location.href);
    const logo = !!a.closest('.bar__brand');
    const same = url.pathname === location.pathname && url.search === location.search;
    if (url.origin !== location.origin || !/^https?:$/.test(url.protocol) || (same && !logo)) return;
    const home = tabs()[0];
    if (logo && !same && home && new URL(home.href, location.href).pathname === url.pathname) { // the logo moves the tabs too
      e.preventDefault();
      home.click();
      return;
    }
    const tab = !!a.closest('.pill'); // v2.js slides the tab first and navigates itself
    if (e.defaultPrevented && !tab) return;
    e.preventDefault();
    const bar = document.querySelector('.bar');
    const from = bar ? bar.getBoundingClientRect().top : 0;
    const el = make();
    if (bar && wide()) { // wherever the header is, it travels to the top while the colour crosses
      const to = topOf(bar);
      bar.classList.remove('is-flow', 'is-gone');
      glide = bar.animate([at(from), at(to)], { duration: IN, easing: ease, fill: 'forwards' });
    }
    const way = from0 || 1;
    store((s) => s.setItem(KEY, `${Date.now()}|${way}`));
    el.animate([{ translate: `${-way * 100}% 0` }, { translate: '0 0' }], { duration: IN, easing: ease, fill: 'both' });
    if (!tab) setTimeout(() => { location.href = url.href; }, IN + 20);
  });
  window.addEventListener('pageshow', (e) => { if (e.persisted) { clear(); store((s) => s.removeItem(KEY)); } });
})();
