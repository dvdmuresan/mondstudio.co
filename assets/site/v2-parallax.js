// MOND:STUDIO v2 — gentle parallax on the landing page images: each picture drifts inside its own frame.
// Uses translate/scale only, off for "reduce motion". Remove the <script> tag in index.html to switch it off.
(() => {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const FRAMES = '.feature__media .media, .showcase, .services__card .media, .cta__media, .cta-vinyl';
  const PICS = '.feature__media .media > img, .feature__media .media > video, .showcase .slide img, .showcase .slide video, .services__card .media img, .cta__media img, .cta__media video, .cta-vinyl img';
  const DRIFT = 5; // % of the frame, each way

  const style = document.createElement('style');
  style.textContent = `
    .px .feature__media .media, .px .services__card .media, .px .cta__media, .px .cta-vinyl { overflow: hidden; }
    ${PICS.split(', ').map((s) => `.px ${s}`).join(', ')} { scale: 1.12; translate: 0 var(--px, 0%); }
    @media (hover: hover) { .px .feature__media .media:hover > img, .px .feature__media .media:hover > video { scale: 1.16; } }`;
  document.head.appendChild(style);
  document.documentElement.classList.add('px');

  const frames = [...document.querySelectorAll(FRAMES)];
  let queued = false;
  const draw = () => {
    queued = false;
    const vh = window.innerHeight;
    frames.forEach((f) => {
      const r = f.getBoundingClientRect();
      if (r.bottom < -50 || r.top > vh + 50) return;
      const p = Math.max(-1, Math.min(1, (r.top + r.height / 2 - vh / 2) / ((vh + r.height) / 2))); // -1 above … 1 below
      f.style.setProperty('--px', `${(-p * DRIFT).toFixed(2)}%`);
    });
  };
  const request = () => { if (!queued) { queued = true; requestAnimationFrame(draw); } };
  window.addEventListener('scroll', request, { passive: true });
  window.addEventListener('resize', request);
  draw();
})();
