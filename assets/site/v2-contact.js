// MOND:STUDIO v2 — contact card that opens from the Contact button, and click-to-copy for every email link.
(() => {
  const EMAIL = 'hello@mondstudio.co';
  const BOOK = 'https://cal.eu/mondstudio';
  const START = window.MONDLocale?.url('/start-a-project/') || '/start-a-project/';
  const ease = 'cubic-bezier(.23, 1, .32, 1)';
  const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

  const style = document.createElement('style');
  style.textContent = `
    .ccard { position: fixed; z-index: 60; width: min(344px, calc(100vw - 20px)); max-height: calc(100svh - 80px); overflow-y: auto; border-radius: 10px;
      background: rgba(228, 229, 232, .55); -webkit-backdrop-filter: blur(24px) saturate(1.2); backdrop-filter: blur(24px) saturate(1.2); color: #0c0c0d;
      font-family: var(--font); letter-spacing: var(--track-tight); }
    .ccard[hidden] { display: none; }
    .ccard-veil, .ccard__close { display: none; }
    @media (max-width: 899px) {
      .ccard-veil { display: block; position: fixed; inset: 0; z-index: 59; background: rgba(0, 0, 0, .7); touch-action: none; }
      .ccard-veil[hidden] { display: none; }
      .ccard { top: 50% !important; right: auto !important; bottom: auto !important; left: 50% !important; translate: -50% -50%; max-height: calc(100svh - 40px) !important; transform-origin: center !important; }
      .ccard__close { display: flex; align-items: center; justify-content: center; position: absolute; top: 10px; right: 10px; width: 44px; height: 44px; padding: 0; border: 0; border-radius: 8px; background: #0c0c0d; color: #fff; font: 500 26px/1 var(--font); cursor: pointer; }
    }
    .ccard__body { display: grid; gap: 28px; padding: 24px; }
    .ccard__label { margin: 0 0 4px; font-size: var(--t-ui); line-height: 16px; color: rgba(12, 12, 13, .58); }
    .ccard__body a { display: block; width: fit-content; font-size: var(--t-m); line-height: var(--lh-m); font-weight: 500; color: #0c0c0d; }
    .ccard__body a:hover { text-decoration: underline; text-underline-offset: 3px; }
    .ccard__foot { display: flex; flex-wrap: wrap; gap: 8px; padding: 16px 24px; background: #0c0c0d; }
    .ccard__book { display: inline-flex; align-items: center; gap: 8px; width: fit-content; height: 40px; padding: 0 14px; white-space: nowrap; border-radius: 8px; background: var(--accent, #bad6fe); color: #0c0c0d; font-size: var(--t-m); font-weight: 500; }
    .ccard__book:hover { background: #fff; color: #0c0c0d; }
    .ccard__book.ccard__start { background: rgba(255, 255, 255, .14); color: #fff; }
    .ccard__book.ccard__start:hover { background: #fff; color: #0c0c0d; }
    .ccard.ccard { width: max-content; max-width: calc(100vw - 20px); }
    .ccard .ccard__book { flex: 1 1 auto; justify-content: center; }
    .copied { position: fixed; z-index: 70; padding: 6px 10px; border-radius: 8px; background: #0c0c0d; color: #fff; font: 500 12px/16px var(--font); pointer-events: none; transform: translateX(-50%); white-space: nowrap; }
  `;
  document.head.appendChild(style);

  const card = document.createElement('div');
  card.className = 'ccard';
  card.id = 'contact-card';
  card.setAttribute('role', 'dialog');
  card.setAttribute('aria-label', 'Contact MOND:STUDIO');
  card.tabIndex = -1;
  card.hidden = true;
  card.innerHTML = `
    <button type="button" class="ccard__close" aria-label="Close contact">&times;</button>
    <div class="ccard__body">
      <div><p class="ccard__label">Email</p><a href="mailto:${EMAIL}">${EMAIL}</a></div>
      <div><p class="ccard__label">Phone</p><a href="tel:+40766502401">+40 766 502 401</a></div>
      <div><p class="ccard__label">Address</p><a href="https://maps.google.com/?q=Calea+Doroban%C8%9Bilor+38,+Cluj-Napoca" target="_blank" rel="noopener">Calea Dorobanților 38<br>Cluj-Napoca, Romania</a></div>
      <div><p class="ccard__label">Social</p><a href="https://www.instagram.com/studio_mond/" target="_blank" rel="noopener">Instagram</a></div>
    </div>
    <div class="ccard__foot"><a class="ccard__book" href="${BOOK}" target="_blank" rel="noopener"><span>Book a call</span><span aria-hidden="true">→</span></a><a class="ccard__book ccard__start" href="${START}">Start a project</a></div>`;
  window.MONDLocale?.translate(card);
  const veil = document.createElement('div');
  veil.className = 'ccard-veil';
  veil.setAttribute('aria-hidden', 'true');
  veil.hidden = true;
  document.body.appendChild(veil);
  document.body.appendChild(card);

  let trigger = null;
  let openedAt = 0;
  const close = (refocus) => {
    if (!trigger) return;
    const t = trigger;
    trigger = null;
    veil.hidden = true;
    t.setAttribute('aria-expanded', 'false');
    const a = card.animate([{ opacity: 1, scale: '1' }, { opacity: 0, scale: calm() ? '1' : '.97' }], { duration: 130, easing: ease });
    a.onfinish = () => { if (!trigger) card.hidden = true; };
    if (refocus) t.focus();
  };
  const open = (from) => {
    // from the mobile menu the card hangs off the ":" button, which stays on screen
    const anchor = from.closest('.menu') ? document.querySelector('.menu-toggle') : from;
    const r = anchor.getBoundingClientRect();
    trigger = anchor;
    openedAt = window.scrollY;
    anchor.setAttribute('aria-expanded', 'true');
    card.hidden = false;
    veil.hidden = false;
    const up = r.top > innerHeight / 2; // the header rides low over the hero: open upwards there
    card.style.right = `${Math.max(10, document.documentElement.clientWidth - r.right)}px`;
    card.style.top = up ? 'auto' : `${r.bottom + 8}px`;
    card.style.bottom = up ? `${innerHeight - r.top + 8}px` : 'auto';
    card.style.maxHeight = `${(up ? r.top : innerHeight - r.bottom) - 18}px`;
    card.style.transformOrigin = `${up ? 'bottom' : 'top'} right`;
    card.animate([{ opacity: 0, scale: calm() ? '1' : '.94' }, { opacity: 1, scale: '1' }], { duration: 220, easing: ease });
    card.focus({ preventScroll: true });
  };

  const copy = async (text) => {
    try { await navigator.clipboard.writeText(text); return true; } catch (e) { /* plain http: fall back */ }
    const t = document.createElement('textarea');
    t.value = text;
    t.style.cssText = 'position:fixed;opacity:0';
    document.body.appendChild(t);
    t.select();
    let ok = false;
    try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
    t.remove();
    return ok;
  };
  let bubble;
  const say = (x, y) => {
    if (bubble) bubble.remove();
    const b = bubble = document.createElement('div');
    b.className = 'copied';
    b.setAttribute('role', 'status');
    document.body.appendChild(b);
    b.textContent = window.MONDLocale?.t('Copied!') || 'Copied!';
    const half = b.offsetWidth / 2 + 8;
    b.style.left = `${Math.min(Math.max(x, half), document.documentElement.clientWidth - half)}px`;
    b.style.top = `${Math.max(8, y - 40)}px`;
    b.animate([{ opacity: 0, translate: calm() ? '0 0' : '0 6px' }, { opacity: 1, translate: '0 0' }], { duration: 160, easing: ease });
    setTimeout(() => { b.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 160, fill: 'forwards' }).onfinish = () => b.remove(); }, 1300);
  };

  document.addEventListener('click', (e) => {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey) return;
    const mail = e.target.closest('a[href^="mailto:"]');
    if (mail) {
      e.preventDefault();
      const r = mail.getBoundingClientRect();
      const x = e.clientX || r.left + r.width / 2;
      const y = e.clientY || r.top;
      const address = mail.getAttribute('href').slice(7).split('?')[0];
      copy(address).then((ok) => { if (ok) say(x, y); else location.href = mail.href; });
      return;
    }
    const link = e.target.closest('.bar__contact, .menu a:not(.menu__talk)');
    if (link && link.getAttribute('href') === BOOK) {
      e.preventDefault();
      if (trigger) close(false); else open(link);
      return;
    }
    if (trigger && !card.contains(e.target)) close(false);
  });
  card.querySelector('.ccard__close').addEventListener('click', () => close(true));
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') close(true);
    if (e.key !== 'Tab' || !trigger || !veil.getClientRects().length) return; // keep focus on the card over the veil
    const items = [...card.querySelectorAll('button, a[href]')];
    const at = items.indexOf(document.activeElement);
    const next = e.shiftKey ? (at <= 0 ? items.length - 1 : at - 1) : (at + 1) % items.length;
    e.preventDefault();
    items[next].focus();
  });
  window.addEventListener('scroll', () => { if (trigger && Math.abs(window.scrollY - openedAt) > 40) close(false); }, { passive: true });
  window.addEventListener('resize', () => close(false));

  const btn = document.querySelector('.bar__contact');
  if (btn) { btn.setAttribute('aria-haspopup', 'dialog'); btn.setAttribute('aria-expanded', 'false'); btn.setAttribute('aria-controls', card.id); }
})();
