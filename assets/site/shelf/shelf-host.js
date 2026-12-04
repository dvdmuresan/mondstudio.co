/* MOND:STUDIO v2 — host for the interactive sideboard (a Hairline figure).
   Loads after hairline-kernel.js and before listening-shelf.js, which calls window.hairline().
   It mounts the figure into .sideboard__stage, turns the figure's read-out into the hover card,
   and walks the figure's tour while the sideboard is on screen (never with reduced motion). */
(() => {
  const host = document.querySelector('[data-shelf]');
  if (!host) return;
  const stage = host.querySelector('.sideboard__stage');
  const card = host.querySelector('.shelf-card');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const title = card.querySelector('.shelf-card__title');
  const text = card.querySelector('.shelf-card__text');
  const video = card.querySelector('.shelf-card__media video');
  const showVideo = (on) => {
    card.classList.toggle('has-video', !!(on && video));
    if (!video) return;
    if (on) {
      if (!video.src && video.dataset.src) video.src = video.dataset.src;
      video.muted = true;
      video.play().catch(() => {});
    } else {
      video.pause();
    }
  };
  // What the hover card says for each object on the shelf (edit freely).
  const LABELS = {
    turntable: ['MOND Session 01', 'Lorem ipsum dolor sit amet, consectetur adipiscing elit. Sed do eiusmod tempor incididunt ut labore.', true],
    vinyl: ['Record sleeves', 'Packaging design'],
    books: ['Books', 'Editorial & graphic design'],
    lamp: ['Lamp', 'Product & 3D design'],
    speakers: ['Speakers', 'Motion & sound'],
    mpc: ['Sampler', 'Made for music people'],
    drawer: ['Drawer', 'Click to open'],
    'drawer-open': ['Surprise!', 'Click to close'],
  };

  window.hairline = (figure) => {
    HL.inject(document);
    stage.setAttribute('data-hairline', figure.name);
    stage.setAttribute('data-hairline-theme', 'light');
    const svg = HL.mk('svg', { viewBox: '0 0 400 320', 'aria-hidden': 'true' }, stage);

    let name = 'rest', pt = null, real = false, stopPt = null, touring = null;

    // stage point (px, relative to the stage) for a viewBox point
    const toPx = ([x, y]) => { const r = stage.getBoundingClientRect(); return [x / 400 * r.width, y / 320 * r.height]; };

    function place(p) {
      const w = host.clientWidth, h = host.clientHeight, cw = card.offsetWidth, ch = card.offsetHeight, gap = 18;
      let x = p[0] + gap, y = p[1] + gap;
      if (x + cw > w - 12) x = p[0] - cw - gap;
      if (y + ch > h - 12) y = p[1] - ch - gap;
      card.style.left = Math.max(12, x) + 'px';
      card.style.top = Math.max(12, y) + 'px';
    }

    function sync() {
      const on = name && name !== 'rest' && (real ? pt : stopPt);
      if (!on) { card.classList.remove('is-on'); showVideo(false); return; }
      const [t, d, withVideo] = LABELS[name] || [name, ''];
      showVideo(withVideo);
      if (title) title.textContent = t;
      if (text) text.textContent = d;
      place(real ? pt : stopPt);
      card.classList.add('is-on');
    }

    const read = {
      get textContent() { return name; },
      set textContent(v) {
        name = v == null ? '' : String(v);
        if (!real) stopPt = null; // during the tour the card waits for the unseen pointer to arrive
        sync();
      },
    };

    const handle = figure.mount({ stage, svg, read }, figure.range[1]);

    const track = (e) => {
      const r = stage.getBoundingClientRect();
      pt = [e.clientX - r.left, e.clientY - r.top];
      real = true; stopPt = null;
      if (card.classList.contains('is-on')) place(pt); else sync();
    };
    stage.addEventListener('pointermove', track);
    stage.addEventListener('pointerdown', track);
    stage.addEventListener('pointerleave', () => { real = false; pt = null; sync(); });

    if (!figure.tour) return;
    const io = new IntersectionObserver(([en]) => {
      if (en.isIntersecting && !touring && !reduce.matches) {
        touring = HL.tour(stage, figure.tour, (i) => {
          const s = figure.tour[i];
          stopPt = s && !real ? toPx(s) : null;
          sync();
        });
      } else if (!en.isIntersecting && touring) {
        touring.stop(); touring = null; stopPt = null; sync();
      }
    }, { threshold: 0.5 });
    io.observe(stage);
    window.addEventListener('pagehide', () => { io.disconnect(); touring?.stop(); handle.destroy(); }, { once: true });
  };
})();
