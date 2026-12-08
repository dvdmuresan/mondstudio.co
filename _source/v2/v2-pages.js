// MOND:STUDIO v2 — inner-page behaviour: Work grid + filters, About accordion, hover previews.
// Shared behaviour (smooth scroll, top bar, reveals, autoplay-in-view) lives in v2.js.
(() => {
  const $ = (s, c = document) => c.querySelector(s);
  const $$ = (s, c = document) => [...c.querySelectorAll(s)];
  const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const t = window.MONDLocale?.t || ((text) => text);
  const root = document.body.dataset.root || '../'; // path from this page to v2/

  // Reveal tiles as they scroll in (120 px into the viewport, as AOS does on studiodumbar.com)
  const revealIO = 'IntersectionObserver' in window ? new IntersectionObserver((entries) => entries.forEach((e) => {
    if (e.isIntersecting) { e.target.classList.add('is-in'); revealIO.unobserve(e.target); }
  }), { rootMargin: '0px 0px -120px 0px' }) : null;
  const reveal = (els) => {
    if (!document.documentElement.classList.contains('js-motion') || !revealIO) { els.forEach((el) => el.classList.add('is-in')); return; }
    els.forEach((el) => revealIO.observe(el));
  };

  // Hover-to-play previews (videos load on first hover)
  const bindPreview = (scope) => $$('video[data-src]:not([data-autoplay])', scope).forEach((v) => {
    const host = v.closest('a, .work-card');
    if (!host || host.dataset.previewBound) return;
    host.dataset.previewBound = '1';
    host.addEventListener('mouseenter', () => {
      if (reduceMotion) return;
      if (!v.src) v.src = v.dataset.src;
      v.play().then(() => v.classList.add('is-playing')).catch(() => {});
    });
    host.addEventListener('mouseleave', () => { v.pause(); v.classList.remove('is-playing'); });
  });

  /* ---------- About: services accordion ---------- */
  $$('.accordion__btn').forEach((btn) => btn.addEventListener('click', () => {
    const open = btn.getAttribute('aria-expanded') === 'true';
    btn.setAttribute('aria-expanded', String(!open));
  }));

  /* ---------- Work ---------- */
  const grid = $('#work-grid');
  const data = window.MOND_WORK_TAXONOMY;
  if (grid && data) {
    const up = '../../'; // from v2/work/ to the site root (media lives there)
    const MEDIA = {
      'walk-with-me': { video: 'media/work-previews/walk-with-me-work-preview.mp4', poster: 'media/work-posters/walk-with-me-work-poster.webp', alt: 'Walk With Me Rainy Days record sleeve' },
      multitool: { video: 'projects/multi-tool/multitool-product-concept-landscape.mp4', poster: 'projects/multi-tool/multitool-orange-front-view.webp', alt: 'Orange Multitool front view' },
      intermezzo: { video: 'media/work-previews/intermezzo-work-preview.mp4', poster: 'optimized/intermezzo-festival-visual-identity.jpg', alt: 'Intermezzo Festival audience in blue light' },
      'maier-jewelry': { video: 'projects/maier-jewelry/FIGMA/maier-jewelry-visual-identity-animation.mp4', poster: 'projects/maier-jewelry/FIGMA/maier-jewelry-wordmark-identity.jpg', alt: 'Maier Jewelry wordmark' },
      'lesser-of-two-evils': { video: 'projects/lesser-of-two-evils/lesser-of-two-evils-widescreen-animation.mp4', poster: 'media/work-posters/lesser-of-two-evils-work-poster.webp', alt: 'Lesser of Two Evils animation still' },
      'marty-restaurants': { img: 'projects/marty-restaurants/images/marty-restaurants-work-preview.webp', alt: 'Open Marty Restaurants menu displaying plated dishes on a wooden table' },
      'friss-kakas': { img: 'projects/friss-kakas/optimized/friss-kakas-work-preview.webp', alt: 'Friss Kakas illustrated project artwork' },
      're-mind': { img: 'media/images/re-mind/re-mind-reflection-toolkit-overview.webp', alt: 'RE:MIND cardboard calendar, card boxes and packaging components' },
      'dream-ville-software': { img: 'projects/dream-ville-software/IMAGES/dream-ville-business-cards-on-metal-grid.jpg', alt: 'Black and purple Dream Ville Software business cards on a metal grid' },
      shinrin: { img: 'projects/shinrin/shinrin-work-preview.webp', alt: 'Shinrin poster with a silhouetted woman holding a pump bottle' },
      'olivo-bistro': { img: 'projects/olivo-bistro/olivo-bistro-work-preview.webp', alt: 'Olivo Bistro identity board with pasta, cocktail and branded cards' },
      macn: { img: 'projects/macn/macn-logo-mark.jpg', alt: 'White MACN logo mark on a black background' },
    };
    // Same order as the live Work page
    const ORDER = ['walk-with-me', 'multitool', 'intermezzo', 'maier-jewelry', 'lesser-of-two-evils', 'marty-restaurants', 'friss-kakas', 're-mind', 'dream-ville-software', 'shinrin', 'olivo-bistro', 'macn'];
    const label = (list, id) => t((data.taxonomies[list].find((x) => x.id === id) || {}).label || '');
    const projects = ORDER.map((id) => data.projects.find((p) => p.id === id)).filter(Boolean);
    const linkFor = (p) => (p.workLinkEnabled ? `${root}${p.id}/` : null);
    const typeFor = (p) => label('projectTypes', p.projectType) || label('disciplines', p.primaryDiscipline);

    const active = new Set();
    const status = $('#work-status');
    const empty = $('#work-empty');
    const listBody = $('#work-list tbody');
    const peek = $('#work-peek');

    // Tile shapes, as on mallerandmond.com: portrait 4/5, square 1/1, wide 16/9
    const AR = {
      'walk-with-me': '1/1', multitool: '4/5', intermezzo: '16/9', 'maier-jewelry': '4/5',
      'lesser-of-two-evils': '16/9', 'marty-restaurants': '4/5', 'friss-kakas': '1/1', 're-mind': '4/5',
      'dream-ville-software': '16/9', shinrin: '4/5', 'olivo-bistro': '1/1', macn: '16/9',
    };
    const ratio = (id) => { const [w, h] = (AR[id] || '1/1').split('/').map(Number); return h / w; };

    // Videos play while their tile is on screen
    const vio = 'IntersectionObserver' in window ? new IntersectionObserver((entries) => entries.forEach((e) => {
      const v = e.target;
      if (e.isIntersecting && !reduceMotion) {
        if (!v.src) v.src = v.dataset.src;
        v.play().then(() => v.classList.add('is-playing')).catch(() => {});
      } else { v.pause(); }
    }), { rootMargin: '100px 0px' }) : null;

    const card = (p) => {
      const m = MEDIA[p.id] || {};
      const href = linkFor(p);
      const media = `<div class="work-card__img">${m.video
        ? `<img src="${up}${m.poster}" alt="${t(m.alt)}" loading="lazy" /><video data-src="${up}${m.video}" muted loop playsinline preload="none" aria-hidden="true"></video>`
        : `<img src="${up}${m.img}" alt="${t(m.alt)}" loading="lazy" />`}</div>`;
      const arrow = '<svg class="work-card__arrow" viewBox="0 0 10 9" aria-hidden="true"><path d="M7.73 3.92 4.55.82 5.39 0 10 4.5 5.39 9l-.84-.82 3.18-3.1H0V3.92h7.73Z" fill="currentColor"/></svg>';
      const dot = '<span class="work-card__dot" aria-hidden="true">·</span>';
      const tagLine = `<span>${p.cardTitle || p.listTitle}</span>${dot}<span>${t(href ? p.cardSubtitle : 'Coming soon')}</span>`;
      const meta = [typeFor(p), p.year].filter(Boolean);
      const cap = `<div class="work-card__body"><span class="work-card__tag"><span class="work-card__line">${tagLine}</span>${href ? arrow : ''}</span>${meta.length ? `<span class="work-card__meta work-card__line"><span>${meta.join(`</span>${dot}<span>`)}</span></span>` : ''}</div>`;
      const tag = href ? 'a' : 'div';
      return `<${tag} class="work-card${href ? '' : ' is-soon'}"${href ? ` href="${href}"` : ''} style="--ar:${AR[p.id] || '1/1'}" data-reveal="mask">${media}${cap}</${tag}>`;
    };

    const colsFor = () => (matchMedia('(max-width: 700px)').matches ? 1 : 3);
    let lastCols = colsFor();

    const render = () => {
      const shown = projects.filter((p) => !active.size || p.workFilterIds.some((f) => active.has(f)));
      // Masonry: each project goes into the currently shortest column
      const n = colsFor(); lastCols = n;
      const cols = Array.from({ length: n }, () => ({ h: 0, html: '' }));
      shown.forEach((p) => {
        const c = cols.reduce((a, b) => (b.h < a.h - 0.001 ? b : a));
        c.html += card(p);
        c.h += ratio(p.id) + 0.03;
      });
      grid.innerHTML = cols.map((c, i) => `<div class="work-col" style="--d:${i * 0.1}s">${c.html}</div>`).join('');
      listBody.innerHTML = shown.map((p) => {
        const href = linkFor(p);
        const name = href ? `<a href="${href}" data-peek="${up}${(MEDIA[p.id] || {}).poster || (MEDIA[p.id] || {}).img}">${p.listTitle}</a>` : `<span class="is-soon">${p.listTitle}<small>${t('Coming soon')}</small></span>`;
        return `<tr><td>${name}</td><td>${typeFor(p)}</td><td>${p.year}</td></tr>`;
      }).join('');
      status.textContent = document.documentElement.lang === 'ro'
        ? `${shown.length} ${shown.length === 1 ? 'proiect afișat' : 'proiecte afișate'}.`
        : `${shown.length} project${shown.length === 1 ? '' : 's'} shown.`;
      empty.hidden = shown.length > 0;
      if (vio) $$('video[data-src]', grid).forEach((v) => vio.observe(v));
      reveal($$('.work-card', grid));
    };
    window.addEventListener('resize', () => { if (colsFor() !== lastCols) render(); });

    // Filters
    const filters = $('#work-filters');
    filters.innerHTML = data.serviceFilterOptions
      .map((o) => `<button type="button" class="toggle" aria-pressed="false" data-id="${o.id}">${t(o.label)}</button>`).join('');
    filters.addEventListener('click', (e) => {
      const b = e.target.closest('button[data-id]');
      if (!b) return;
      const on = b.getAttribute('aria-pressed') !== 'true';
      b.setAttribute('aria-pressed', String(on));
      on ? active.add(b.dataset.id) : active.delete(b.dataset.id);
      render();
    });
    $('#work-empty button')?.addEventListener('click', () => {
      active.clear();
      $$('button[data-id]', filters).forEach((b) => b.setAttribute('aria-pressed', 'false'));
      render();
    });

    // Grid / list switch
    const list = $('#work-list');
    $$('[data-view]').forEach((b) => b.addEventListener('click', () => {
      const v = b.dataset.view;
      $$('[data-view]').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
      grid.hidden = v !== 'grid';
      list.hidden = v !== 'list';
    }));

    // List: image peek follows the pointer
    listBody.addEventListener('mousemove', (e) => {
      const a = e.target.closest('a[data-peek]');
      if (!a) { peek.classList.remove('is-on'); return; }
      const img = peek.querySelector('img');
      if (img.getAttribute('src') !== a.dataset.peek) img.src = a.dataset.peek;
      peek.style.left = `${e.clientX + 24}px`;
      peek.style.top = `${e.clientY - 90}px`;
      peek.classList.add('is-on');
    });
    listBody.addEventListener('mouseleave', () => peek.classList.remove('is-on'));

    render();
  }

  bindPreview(document);
})();

/* Case studies: the info card shows the first paragraph; + opens the full text. */
(() => {
  const more = document.querySelector('.info__more');
  if (!more) return;
  const info = more.closest('.info');
  const text = info.querySelector('.info__text');
  info.classList.add('is-collapsible');
  const first = text.children[1];
  more.hidden = !(text.children.length > 2 || (first && first.scrollHeight > first.clientHeight + 1));
  more.addEventListener('click', () => {
    const open = info.classList.toggle('open');
    more.textContent = open ? '−' : '+';
    more.setAttribute('aria-expanded', open);
    more.setAttribute('aria-label', open ? 'Show less' : 'Show full description');
  });
})();

/* About: service image slider. */
(() => {
  const slider = document.querySelector('.slider');
  if (!slider) return;
  const slides = [...slider.querySelectorAll(':scope > img')];
  const count = slider.querySelector('.slider__count');
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let i = 0, wipe = null;
  slider.querySelectorAll('[data-step]').forEach((b) => b.addEventListener('click', () => {
    const step = Number(b.dataset.step), prev = slides[i];
    if (wipe) wipe.cancel();
    slides.forEach((s) => s.classList.remove('is-leaving'));
    prev.classList.remove('is-current');
    i = (i + step + slides.length) % slides.length;
    slides[i].classList.add('is-current');
    if (!still && slides[i].animate) {
      // Vertical wipe: forward rises from the bottom, back drops from the top.
      prev.classList.add('is-leaving');
      const from = step > 0 ? 'inset(100% 0 0 0)' : 'inset(0 0 100% 0)';
      wipe = slides[i].animate({ clipPath: [from, 'inset(0 0 0 0)'] }, { duration: 900, easing: 'cubic-bezier(.23, 1, .32, 1)', fill: 'backwards' });
      wipe.onfinish = () => prev.classList.remove('is-leaving');
    }
    count.textContent = `${i + 1}/${slides.length}`;
  }));
})();

/* Services: cards stack on scroll; covered cards shrink slightly. */
(() => {
  const stack = document.querySelector('.stack');
  if (!stack) return;
  const cards = [...stack.children];
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let tops = [];
  const num = (v) => parseFloat(v) || 0;
  const layout = () => {
    const bar = getComputedStyle(document.querySelector('.bar'));
    const base = num(bar.getPropertyValue('--bar-top')) + num(bar.getPropertyValue('--bar-h')) + 16;
    const step = num(getComputedStyle(stack).getPropertyValue('--step'));
    // a card taller than the screen sticks only once its bottom has been seen
    tops = cards.map((c, i) => Math.min(base + i * step, innerHeight - c.offsetHeight - 8));
    cards.forEach((c, i) => { c.style.setProperty('--top', `${tops[i]}px`); c.style.marginBottom = `${(cards.length - 1 - i) * step}px`; });
    paint();
  };
  const paint = () => {
    if (still) return;
    const covered = cards.map((c, i) => (i ? Math.min(1, Math.max(0, 1 - (c.getBoundingClientRect().top - tops[i]) / c.offsetHeight)) : 0));
    let depth = 0;
    for (let i = cards.length - 1; i >= 0; i--) {
      cards[i].style.transform = depth ? `scale(${1 - depth * 0.025})` : '';
      depth += covered[i];
    }
  };
  addEventListener('scroll', () => requestAnimationFrame(paint), { passive: true });
  addEventListener('resize', layout);
  addEventListener('load', layout);
  if (document.fonts) document.fonts.ready.then(layout);
  layout();
  // jump links: sticky cards need their position in the flow, not on screen
  document.querySelectorAll('.svc-jump a').forEach((a) => a.addEventListener('click', (e) => {
    e.preventDefault();
    const n = cards.findIndex((c) => `#${c.id}` === a.getAttribute('href'));
    const gap = num(getComputedStyle(stack).rowGap);
    let y = stack.getBoundingClientRect().top + scrollY;
    cards.slice(0, n).forEach((c) => { y += c.offsetHeight + num(c.style.marginBottom) + gap; });
    cards.slice(1, n + 1).forEach((c) => { y += num(getComputedStyle(c).marginTop); });
    scrollTo(0, y - Math.max(tops[n], 70)); // tall cards: land on their top
  }));
})();
