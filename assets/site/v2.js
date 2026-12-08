// MOND:STUDIO v2 — progressive enhancements. No build step, no dependencies.
(() => {
  const root = document.documentElement;
  const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const $ = (s, c = document) => c.querySelector(s);
  const $$ = (s, c = document) => [...c.querySelectorAll(s)];

  /* ---------- Page intro ---------- */
  const markLoaded = () => requestAnimationFrame(() => root.classList.add('is-loaded'));
  if (document.readyState === 'complete') markLoaded();
  else { window.addEventListener('load', markLoaded, { once: true }); setTimeout(markLoaded, 1200); }

  /* ---------- Scrolling: native ---------- */
  let lenis = null;
  const scrollToY = (target) => {
    if (lenis) lenis.scrollTo(target, { duration: 1.6 });
    else if (typeof target === 'number') window.scrollTo({ top: target, behavior: 'auto' });
    else target.scrollIntoView({ behavior: 'auto' });
  };
  // Native scrolling, as on cm.supply: no wheel smoothing (Lenis removed 2026-12-02).
  $$('[data-scroll-top]').forEach((a) => a.addEventListener('click', (e) => { e.preventDefault(); scrollToY(0); }));
  $$('a[href^="#"]:not([data-scroll-top])').forEach((a) => a.addEventListener('click', (e) => {
    const target = a.getAttribute('href').length > 1 && document.querySelector(a.getAttribute('href'));
    if (!target) return;
    e.preventDefault();
    if (lenis) lenis.scrollTo(target, { offset: -(bar.offsetHeight + 2 * gutter()), duration: 1.6 });
    else target.scrollIntoView({ behavior: 'auto' });
  }));

  /* ---------- Top bar: bottom of hero → below hero → sticky at top ---------- */
  const bar = $('.bar');
  const hero = $('.hero');
  const gutter = () => parseFloat(getComputedStyle(bar).paddingLeft) || 16;
  let barTick = false;
  const placeBar = () => {
    barTick = false;
    if (!hero) { // pages without a hero: the bar simply sits at the top
      bar.style.setProperty('--bar-y', `${parseFloat(getComputedStyle(bar).getPropertyValue('--bar-top')) || 16}px`);
      bar.classList.add('is-stuck');
      bar.classList.remove('is-over-hero');
      return;
    }
    if (matchMedia('(max-width: 899px)').matches) { // phones: the header stays at the top, as on the old site
      bar.classList.remove('is-flow');
      bar.classList.toggle('is-over-hero', hero.getBoundingClientRect().bottom > 40);
      return;
    }
    const g = gutter();
    const h = bar.offsetHeight;
    const heroH = hero.offsetHeight;
    const startGap = parseFloat(getComputedStyle(bar).getPropertyValue('--bar-start')) || 14;
    const start = Math.min(heroH, window.innerHeight) - startGap - h; // inside the hero, near the bottom
    const below = heroH + g - window.scrollY;                    // locked just under the hero
    const top = parseFloat(getComputedStyle(bar).getPropertyValue('--bar-top')) || 16;
    const y = Math.max(top, Math.min(start, below));             // then sticky at the top
    // While the bar rides just under the hero it is positioned in the document
    // (absolute), so the browser scrolls it natively: no one-frame lag / wobble.
    // Only the two resting phases (inside the hero, stuck at the top) are fixed.
    const flowing = y === below && below > top && below < start;
    bar.classList.toggle('is-flow', flowing);
    bar.style.setProperty('--bar-y', `${(flowing ? heroH + g : y).toFixed(2)}px`);
    bar.classList.toggle('is-stuck', y <= top + 0.5);
    bar.classList.toggle('is-over-hero', y + h / 2 < heroH - window.scrollY);
  };
  const requestBar = () => { if (!barTick) { barTick = true; requestAnimationFrame(placeBar); } };
  window.addEventListener('scroll', requestBar, { passive: true });
  window.addEventListener('resize', requestBar);
  placeBar();


  /* ---------- Navigation: sliding tab indicator ----------
     A light indicator stretches from the current tab to the new one, then settles.
     The landing page starts with no tab selected. Page links wait for the slide. */
  (() => {
    const pill = $('.pill');
    if (!pill) return;
    const items = $$('.pill__item', pill);
    const ind = document.createElement('span');
    ind.className = 'pill__ind'; ind.setAttribute('aria-hidden', 'true');
    pill.prepend(ind); pill.classList.add('has-ind');
    let current = items.find((a) => a.classList.contains('is-active')) || null;
    const box = (el) => ({ x: el.offsetLeft, w: el.offsetWidth });
    const set = (x, w) => { ind.style.setProperty('--ind-x', `${x}px`); ind.style.setProperty('--ind-w', `${w}px`); };
    const mark = (el) => items.forEach((a) => a.classList.toggle('is-on', a === el));
    const snap = () => {
      ind.classList.remove('is-moving');
      if (!current) { ind.classList.add('is-hidden'); mark(null); return; }
      ind.classList.remove('is-hidden'); const b = box(current); set(b.x, b.w); mark(current);
    };
    let timer;
    const go = (el) => {
      if (el === current) return;
      const prev = current; current = el; clearTimeout(timer);
      if (reduceMotion) { snap(); return; }
      const b = box(el);
      if (!prev) {                                    // nothing selected yet: appear on the tab
        set(b.x, b.w); mark(el);
        requestAnimationFrame(() => { ind.classList.add('is-moving'); ind.classList.remove('is-hidden'); });
        return;
      }
      const a = box(prev);
      ind.classList.add('is-moving');
      const left = Math.min(a.x, b.x), right = Math.max(a.x + a.w, b.x + b.w);
      set(left, right - left);                       // stretch over both tabs
      mark(el);
      timer = setTimeout(() => set(b.x, b.w), 230);  // then settle on the new one
    };
    snap();
    window.addEventListener('resize', snap);
    if (document.fonts) document.fonts.ready.then(snap);

    items.forEach((a) => a.addEventListener('click', (e) => {
      const url = new URL(a.href, location.href);
      const samePage = url.pathname === location.pathname;
      go(a);
      if (samePage || e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0 || reduceMotion) return;
      e.preventDefault();
      setTimeout(() => { location.href = a.href; }, 480);
    }));
  })();

  /* ---------- Hide the header (logo + navigation) once the footer reaches it ---------- */
  (() => {
    const foot = $('.foot');
    if (!foot || !bar) return;
    const check = () => {
      const zone = bar.getBoundingClientRect().bottom + 8;
      bar.classList.toggle('is-gone', foot.getBoundingClientRect().top <= zone);
    };
    window.addEventListener('scroll', check, { passive: true });
    window.addEventListener('resize', check);
    check();
  })();

  /* ---------- Hero video: pause when off screen ---------- */
  const heroVideo = $('.hero__video');
  if (heroVideo && reduceMotion) {
    heroVideo.autoplay = false;
    heroVideo.pause();
  } else if (heroVideo) {
    new IntersectionObserver(([e]) => {
      if (e.isIntersecting) heroVideo.play().catch(() => {}); else heroVideo.pause();
    }).observe(heroVideo);
  }

  /* ---------- Lazy videos ---------- */
  const playVideo = (v) => {
    if (reduceMotion) return;
    if (!v.src && v.dataset.src) v.src = v.dataset.src;
    v.play().then(() => v.classList.add('is-playing')).catch(() => {});
  };
  const stopVideo = (v) => { v.pause(); v.classList.remove('is-playing'); };

  // Hover-to-play previews in the cascade
  $$('.cascade video[data-src]').forEach((v) => {
    const item = v.closest('.cascade__item');
    item.addEventListener('mouseenter', () => playVideo(v));
    item.addEventListener('mouseleave', () => stopVideo(v));
  });
  // Autoplay-in-view videos (CTA)
  const autoIO = new IntersectionObserver((entries) => entries.forEach((e) => {
    e.isIntersecting ? playVideo(e.target) : stopVideo(e.target);
  }), { rootMargin: '200px 0px' });
  $$('video[data-autoplay]').forEach((v) => autoIO.observe(v));

  /* ---------- Showcase gallery with thumbnail wheel ---------- */
  const showcase = $('.showcase');
  if (showcase) {
    const slides = $$('.slide', showcase);
    const wheel = $('.showcase__wheel', showcase);
    const caption = $('.showcase__caption', showcase);
    const title = $('#sc-title'), cat = $('#sc-cat'), idx = $('#sc-index');
    const n = slides.length;
    let active = 0, timer = null, inView = false, hovering = false, showcaseWipe = null;

    // Five slots: −2 … +2 around the active slide.
    const slots = [-2, -1, 0, 1, 2].map((d) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'thumb';
      b.dataset.dist = String(Math.abs(d));
      b.innerHTML = '<img alt="" width="30" height="30" />';
      b.addEventListener('click', () => go(active + d));
      wheel.appendChild(b);
      return { el: b, d };
    });
    const paintWheel = () => slots.forEach(({ el, d }) => {
      const s = slides[(active + d + n) % n];
      el.querySelector('img').src = s.dataset.thumb;
      el.setAttribute('aria-label', `Show ${s.dataset.title}`);
      if (d === 0) el.setAttribute('aria-current', 'true'); else el.removeAttribute('aria-current');
    });

    const go = (i, dir) => {
      const next = (i + n) % n;
      if (next === active) return;
      const step = dir ?? (((next - active + n) % n) <= n / 2 ? 1 : -1);
      const prev = slides[active];
      if (showcaseWipe) showcaseWipe.cancel();
      slides.forEach((s) => s.classList.remove('is-leaving'));
      prev.classList.remove('is-active');
      const pv = $('video', prev); if (pv) stopVideo(pv);
      active = next;
      const cur = slides[active];
      cur.classList.add('is-active');
      if (!reduceMotion && cur.animate) {
        // Vertical wipe: the next project rises from the bottom going forward, drops from the top going back.
        prev.classList.add('is-leaving');
        const from = step > 0 ? 'inset(100% 0 0 0)' : 'inset(0 0 100% 0)';
        showcaseWipe = cur.animate({ clipPath: [from, 'inset(0 0 0 0)'] }, { duration: 900, easing: 'cubic-bezier(.23, 1, .32, 1)', fill: 'backwards' });
        showcaseWipe.onfinish = () => prev.classList.remove('is-leaving');
      }
      const cv = $('video', cur); if (cv && inView) playVideo(cv);

      caption.classList.add('is-changing');
      setTimeout(() => {
        title.textContent = cur.dataset.title;
        cat.textContent = cur.dataset.cat;
        if (idx) idx.textContent = String(active + 1).padStart(2, '0');
        caption.classList.remove('is-changing');
      }, reduceMotion ? 0 : 280);

      paintWheel();
      wheel.classList.remove('is-shift-up', 'is-shift-down');
      void wheel.offsetWidth;
      wheel.classList.add(step > 0 ? 'is-shift-up' : 'is-shift-down');
      restart();
    };

    const restart = () => {
      clearInterval(timer);
      if (!reduceMotion && inView && !hovering) timer = setInterval(() => go(active + 1, 1), 5000);
    };

    paintWheel();
    showcase.addEventListener('mouseenter', () => { hovering = true; restart(); });
    showcase.addEventListener('mouseleave', () => { hovering = false; restart(); });
    showcase.addEventListener('focusin', () => { hovering = true; restart(); });
    showcase.addEventListener('focusout', () => { hovering = false; restart(); });
    showcase.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowDown' || e.key === 'ArrowRight') { e.preventDefault(); go(active + 1, 1); }
      if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') { e.preventDefault(); go(active - 1, -1); }
    });
    // Wheel over the thumbnails scrolls through projects
    let wheelLock = 0;
    wheel.addEventListener('wheel', (e) => {
      e.preventDefault(); e.stopPropagation();
      const now = Date.now();
      if (now - wheelLock < 450 || Math.abs(e.deltaY) < 4) return;
      wheelLock = now;
      go(active + (e.deltaY > 0 ? 1 : -1), e.deltaY > 0 ? 1 : -1);
    }, { passive: false });
    wheel.setAttribute('data-lenis-prevent', '');
    // Swipe on touch
    let sx = 0, sy = 0;
    showcase.addEventListener('touchstart', (e) => { sx = e.touches[0].clientX; sy = e.touches[0].clientY; }, { passive: true });
    showcase.addEventListener('touchend', (e) => {
      const dx = e.changedTouches[0].clientX - sx, dy = e.changedTouches[0].clientY - sy;
      if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) go(active + (dx < 0 ? 1 : -1), dx < 0 ? 1 : -1);
    }, { passive: true });

    new IntersectionObserver(([e]) => {
      inView = e.isIntersecting;
      const v = $('video', slides[active]);
      if (v) inView ? playVideo(v) : stopVideo(v);
      restart();
    }, { threshold: 0.35 }).observe(showcase);
  }

  /* ---------- Services: hover / focus / tap swaps image + copy ---------- */
  const list = $('#service-list');
  if (list) {
    const buttons = $$('button', list);
    const link = $('#service-link');
    const [imgA, imgB] = $$('img', link);
    const desc = $('#service-desc');
    const lead = $('#service-lead'), body = $('#service-body'), project = $('#service-project');
    buttons.forEach((b) => b.setAttribute('aria-pressed', String(b.classList.contains('is-active'))));
    const warmServiceImages = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return;
      warmServiceImages.disconnect();
      buttons.slice(1).forEach((button) => {
        const image = new Image();
        image.fetchPriority = 'low';
        image.src = button.dataset.img;
      });
    }, { rootMargin: '500px 0px' });
    warmServiceImages.observe(list);
    let swapTimer, wipeAnim, prev = buttons[0];
    const activate = (btn) => {
      if (btn.classList.contains('is-active')) return;
      buttons.forEach((b) => {
        b.classList.toggle('is-active', b === btn);
        b.setAttribute('aria-pressed', String(b === btn));
      });
      const [cur, next] = imgA.classList.contains('is-current') ? [imgA, imgB] : [imgB, imgA];
      const back = buttons.indexOf(btn) < buttons.indexOf(prev);
      prev = btn;
      if (wipeAnim) wipeAnim.cancel();
      imgA.classList.remove('is-leaving'); imgB.classList.remove('is-leaving');
      next.src = btn.dataset.img;
      next.classList.add('is-current'); next.removeAttribute('aria-hidden');
      cur.classList.remove('is-current'); cur.setAttribute('aria-hidden', 'true');
      if (!reduceMotion && next.animate) {
        // Vertical wipe: the new image rises from the bottom going down the list, and drops from the top going back.
        cur.classList.add('is-leaving');
        const from = back ? 'inset(0 0 100% 0)' : 'inset(100% 0 0 0)';
        wipeAnim = next.animate({ clipPath: [from, 'inset(0 0 0 0)'] }, { duration: 900, easing: 'cubic-bezier(.23, 1, .32, 1)', fill: 'backwards' });
        wipeAnim.onfinish = () => cur.classList.remove('is-leaving');
      }
      link.href = btn.dataset.href;
      link.setAttribute('aria-label', `${document.documentElement.lang === 'ro' ? 'Vezi' : 'View'} ${btn.dataset.project}`);
      if (project) project.textContent = btn.dataset.project;
      desc.classList.add('is-changing');
      clearTimeout(swapTimer);
      swapTimer = setTimeout(() => {
        lead.textContent = btn.dataset.lead;
        body.textContent = btn.dataset.body;
        desc.classList.remove('is-changing');
      }, reduceMotion ? 0 : 220);
    };
    // Scroll walks the highlight through the list: one service per step while the list crosses the screen
    let svcTick = false;
    const scrollPick = () => {
      svcTick = false;
      const r = list.getBoundingClientRect(), vh = window.innerHeight;
      if (r.bottom < 0 || r.top > vh) return;
      const start = vh * 0.75, end = vh * 0.3;              // list top at 75 % → list bottom at 30 %
      const span = (r.height + start - end) || 1;
      const p = Math.min(1, Math.max(0, (start - r.top) / span));
      activate(buttons[Math.min(buttons.length - 1, Math.floor(p * buttons.length))]);
    };
    window.addEventListener('scroll', () => { if (!svcTick) { svcTick = true; requestAnimationFrame(scrollPick); } }, { passive: true });

    buttons.forEach((b) => {
      b.addEventListener('mouseenter', () => activate(b));
      b.addEventListener('focus', () => activate(b));
      b.addEventListener('click', () => activate(b));
    });
  }

  /* ---------- Scroll reveals ---------- */
  if (root.classList.contains('js-motion') && 'IntersectionObserver' in window) {
    $$('[data-reveal="lines"]').forEach((el) => $$('.line', el).forEach((l, i) => l.style.setProperty('--i', i)));
    $$('[data-reveal="stagger"]').forEach((el) => [...el.children].forEach((c, i) => c.style.setProperty('--i', i)));
    const io = new IntersectionObserver((entries) => entries.forEach((e) => {
      if (!e.isIntersecting) return;
      e.target.classList.add('is-in');
      io.unobserve(e.target);
    }), { rootMargin: '0px 0px -8% 0px', threshold: 0.01 });
    $$('[data-reveal]:not([data-reveal="mask"])').forEach((el) => io.observe(el));

    // Mask reveals start fully clipped, which IntersectionObserver treats as invisible,
    // so these are checked against the viewport on scroll instead.
    let masks = $$('[data-reveal="mask"]');
    const checkMasks = () => {
      if (!masks.length) return;
      const limit = window.innerHeight - 120; // as AOS on studiodumbar.com
      masks = masks.filter((el) => {
        const r = el.getBoundingClientRect();
        if (r.top < limit && r.bottom > 0) { el.classList.add('is-in'); return false; }
        return true;
      });
      if (!masks.length) window.removeEventListener('scroll', onMaskScroll);
    };
    let maskTick = false;
    const onMaskScroll = () => {
      if (maskTick) return;
      maskTick = true;
      requestAnimationFrame(() => { maskTick = false; checkMasks(); });
    };
    window.addEventListener('scroll', onMaskScroll, { passive: true });
    window.addEventListener('resize', onMaskScroll);
    checkMasks();
    // At the very bottom of the page, show anything still waiting.
    window.addEventListener('scroll', () => {
      if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4) {
        $$('[data-reveal]:not(.is-in)').forEach((el) => el.classList.add('is-in'));
      }
    }, { passive: true });
  } else {
    root.classList.remove('js-motion');
  }

  /* ---------- Parallax ---------- */
  const parallaxEls = []; // parallax switched off: plain native scroll, as on cm.supply
  let ticking = false;
  function updateParallax() {
    if (ticking || !parallaxEls.length) return;
    ticking = true;
    requestAnimationFrame(() => {
      ticking = false;
      const vh = window.innerHeight;
      const y = window.scrollY;
      parallaxEls.forEach((el) => {
        const f = parseFloat(el.dataset.parallax) || 0;
        if (el.classList.contains('hero__media')) {
          if (y > vh * 1.2) return;
          el.style.transform = `translate3d(0, ${(y * f).toFixed(1)}px, 0)`;
          return;
        }
        const r = el.getBoundingClientRect();
        if (r.bottom < -100 || r.top > vh + 100) return;
        const offset = (r.top + r.height / 2 - vh / 2) * f;
        el.style.transform = `translate3d(0, ${offset.toFixed(1)}px, 0)`;
      });
    });
  }
  // Only on wide screens: the stacked mobile layout stays static.
  if (parallaxEls.length && matchMedia('(min-width: 900px)').matches) {
    window.addEventListener('scroll', updateParallax, { passive: true });
    window.addEventListener('resize', updateParallax);
    updateParallax();
  } else {
    parallaxEls.length = 0;
  }
})();

/* ---------- Mobile menu, as on the old mondstudio.co: logo left, ":" right, full-screen blurred overlay ---------- */
(() => {
  const bar = document.querySelector('.bar');
  const pill = bar && bar.querySelector('.pill');
  if (!pill) return;
  const t = window.MONDLocale?.t || ((text) => text);
  const link = (label) => [...pill.querySelectorAll('a')].find((a) => a.textContent.trim() === t(label));
  const contact = bar.querySelector('.bar__contact');
  const words = (text) => text.split(' ').map((w) => `<span class="menu__word">${w}</span>`).join(' ');

  const menu = document.createElement('nav');
  menu.className = 'menu';
  menu.id = 'mobile-menu';
  menu.setAttribute('aria-label', t('Mobile navigation'));
  const add = (label, from, cls) => {
    if (!from) return;
    const a = document.createElement('a');
    a.href = from.getAttribute('href');
    if (cls) a.className = cls;
    if (from.classList.contains('is-active')) a.setAttribute('aria-current', 'page');
    a.innerHTML = words(t(label));
    menu.appendChild(a);
  };
  add('Work', link('Work'));
  add('Services', link('Services'));
  add('About', link('About'));
  add('Contact', contact);
  add("Let's talk", contact, 'menu__talk');

  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'menu-toggle';
  btn.setAttribute('aria-controls', menu.id);
  btn.innerHTML = '<span aria-hidden="true">:</span>';
  bar.appendChild(btn);
  document.body.appendChild(menu);
  bar.classList.add('has-menu');

  const background = document.querySelectorAll('main, .foot');
  const set = (open, keyboard = false) => {
    const focusWasInMenu = menu.contains(document.activeElement);
    document.documentElement.classList.toggle('menu-open', open);
    background.forEach((element) => { element.inert = open; });
    menu.inert = !open;
    btn.setAttribute('aria-expanded', String(open));
    btn.setAttribute('aria-label', t(open ? 'Close menu' : 'Open menu'));

    if (open && keyboard) menu.querySelector('a')?.focus({ preventScroll: true });
    else if (focusWasInMenu) {
      const opener = btn.getClientRects().length ? btn : bar.querySelector('.bar__brand');
      opener?.focus({ preventScroll: true });
    }
  };
  set(false);
  btn.addEventListener('click', (e) => set(!document.documentElement.classList.contains('menu-open'), e.detail === 0));
  menu.addEventListener('click', (e) => { if (e.target.closest('a')) set(false); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') set(false); });
  matchMedia('(min-width: 900px)').addEventListener('change', () => set(false));
  window.addEventListener('pageshow', () => set(false));
  const scrolled = () => document.documentElement.classList.toggle('has-scrolled', window.scrollY > 40);
  window.addEventListener('scroll', scrolled, { passive: true });
  scrolled();
})();
