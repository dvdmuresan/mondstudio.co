// MOND:STUDIO v2 — quiet entrance motion for text and images.
// Rules (after Emil Kowalski's design-engineering notes): strong ease-out, only opacity / translate / scale,
// short stagger, plays once, never blocks input, no movement when the visitor asks for reduced motion.
// Loaded in <head> without defer, so nothing flashes before it is hidden. Remove the <script> tag to switch it off.
(() => {
  const root = document.documentElement;
  if (!('IntersectionObserver' in window) || !Element.prototype.animate) return;

  const TEXT = [
    '.intro .line', '.intro-sub',
    '[data-reveal="up"]:not(.cta)', '[data-reveal="stagger"] > *', '[data-reveal="lines"]:not(.intro) .line',
    '.svc-top > *', '.svc__copy > .svc__title', '.svc__about', '.svc__bottom', '.svc-split > *', '.svc-contact > *',
    '.about-block', '.work-list tbody tr'
  ];
  const MEDIA = ['[data-reveal="mask"]', '.svc__media', '.work-card'];
  const all = [...TEXT, ...MEDIA].join(',');

  const style = document.createElement('style');
  style.textContent = `@media screen { ${[...TEXT, ...MEDIA].map((s) => `.mo ${s}:not(.mo-in)`).join(',')} { opacity: 0; } }`;
  document.head.appendChild(style);
  root.classList.add('mo');
  let ready = false;
  setTimeout(() => { if (!ready) root.classList.remove('mo'); }, 3000); // never leave the page blank

  const start = () => {
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const ease = 'cubic-bezier(.23, 1, .32, 1)';
    const show = (el, delay, instant) => {
      el.classList.add('mo-in');
      if (instant) return;
      const media = el.matches(MEDIA.join(','));
      const from = { opacity: 0 };
      if (!calm) { if (media) from.scale = '.965'; from.translate = media ? '0 16px' : '0 14px'; }
      const to = { opacity: 1 };
      if (!calm) { if (media) to.scale = '1'; to.translate = '0 0'; }
      el.animate([from, to], { duration: media ? 800 : 600, delay: delay + (performance.now() < 1500 && root.dataset.arriving ? 260 : 0), easing: ease, fill: 'backwards' });
    };
    const io = new IntersectionObserver((entries) => {
      let i = 0;
      entries
        .filter((e) => e.isIntersecting || e.boundingClientRect.bottom <= 0)
        .sort((a, b) => (a.target.compareDocumentPosition(b.target) & 4 ? -1 : 1))
        .forEach((e) => {
          const passed = e.boundingClientRect.bottom <= 0; // jumped past it: just show
          show(e.target, passed ? 0 : Math.min(i++, 6) * 70, passed);
          io.unobserve(e.target);
        });
    }, { threshold: 0.01 });
    const seen = new WeakSet();
    const watch = () => document.querySelectorAll(all).forEach((el) => { if (!seen.has(el)) { seen.add(el); io.observe(el); } });
    watch();
    new MutationObserver(watch).observe(document.body, { childList: true, subtree: true }); // work grid is rendered later
    // keyboard users never land on something still hidden
    document.addEventListener('focusin', (e) => { const el = e.target.closest(all); if (el && !el.classList.contains('mo-in')) show(el, 0, true); });
    ready = true;
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, { once: true });
  else start();
})();
