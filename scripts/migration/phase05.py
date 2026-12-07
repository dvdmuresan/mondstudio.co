"""Preserve v2 presentation while improving media loading and keyboard access."""
import html
import json
import re
from pathlib import Path

FONT = '/assets/fonts/mona-sans-variable.woff2'
DIMENSIONS = json.loads(Path(__file__).with_name('phase05-images.json').read_text())


def replace(text, old, new):
    assert text.count(old) == 1, f'Phase 05 expected one source match: {old[:80]}'
    return text.replace(old, new)


def update(path, edits):
    text = path.read_text()
    for old, new in edits:
        text = replace(text, old, new)
    path.write_text(text)


def enrich_assets(root):
    assets = root / 'assets/site'
    update(assets / 'v2.css', [
        ('src: url("/assets/fonts/mona-sans-variable.ttf") format("truetype");',
         f'src: url("{FONT}") format("woff2"), url("/assets/fonts/mona-sans-variable.ttf") format("truetype");'),
        ('.pill__item:hover { color: var(--ink); }',
         '''.pill__item:hover { color: var(--ink); }
@media (min-width: 900px) {
  .pill__item::after {
    content: "";
    position: absolute;
    inset-inline-end: clamp(8px, calc(13 * var(--u)), 12px);
    top: 50%;
    width: 4px;
    height: 4px;
    transform: translateY(-50%);
    border-radius: 50%;
    background: currentColor;
    opacity: .5;
    pointer-events: none;
  }
}'''),
        ('.cta-row { grid-template-columns: 1fr; gap: 8px;',
         '.cta-row { grid-template-columns: minmax(0, 1fr); gap: 8px;'),
        ('.cta, .cta-row .cta { grid-template-columns: 1fr; margin:',
         '.cta, .cta-row .cta { grid-template-columns: minmax(0, 1fr); margin:'),
        ('font-size: min(13px, 3.35vw); white-space: nowrap;',
         'font-size: min(13px, 3.35vw); white-space: normal;'),
        ('.menu-open .menu { opacity: 1; visibility: visible; }',
         '.menu-open .menu { opacity: 1; visibility: visible; }\n  .menu a:focus-visible { outline-color: #fff; }'),
        ('font: 460 33px/1.52 "Mona Sans", sans-serif;',
         'font: 500 33px/1.52 var(--font);'),
    ])
    update(assets / 'v2.js', [
        ('''  if (heroVideo) {
    new IntersectionObserver''', '''  if (heroVideo && reduceMotion) {
    heroVideo.autoplay = false;
    heroVideo.pause();
  } else if (heroVideo) {
    new IntersectionObserver'''),
        ('''    buttons.forEach((b) => { const i = new Image(); i.src = b.dataset.img; }); // preload''',
         '''    buttons.forEach((b) => b.setAttribute('aria-pressed', String(b.classList.contains('is-active'))));
    const warmServiceImages = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return;
      warmServiceImages.disconnect();
      buttons.slice(1).forEach((button) => {
        const image = new Image();
        image.fetchPriority = 'low';
        image.src = button.dataset.img;
      });
    }, { rootMargin: '500px 0px' });
    warmServiceImages.observe(list);'''),
        ('''      buttons.forEach((b) => b.classList.toggle('is-active', b === btn));''',
         '''      buttons.forEach((b) => {
        b.classList.toggle('is-active', b === btn);
        b.setAttribute('aria-pressed', String(b === btn));
      });'''),
        ('''  const set = (open) => {
    document.documentElement.classList.toggle('menu-open', open);
    btn.setAttribute('aria-expanded', String(open));
    btn.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
  };''', '''  const background = document.querySelectorAll('main, .foot');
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
  };'''),
    ])
    update(assets / 'v2-pages.js', [
        ("}), { rootMargin: '100px 0px' }) : null;", "})) : null;"),
        ('    const render = () => {\n      const shown', '    const render = (initial = false) => {\n      const shown'),
        ('''      grid.innerHTML = cols.map((c, i) => `<div class="work-col" style="--d:${i * 0.1}s">${c.html}</div>`).join('');''',
         '''      // The static desktop grid already has this layout and the same cards.
      if (!initial || n !== 3 || !grid.firstElementChild) {
        $$('video[data-src]', grid).forEach((video) => video.pause());
        vio?.disconnect();
        grid.innerHTML = cols.map((c, i) => `<div class="work-col" style="--d:${i * 0.1}s">${c.html}</div>`).join('');
      }'''),
        ('''    render();
  }

  bindPreview(document);''', '''    render(true);
  }

  bindPreview(document);'''),
    ])


def add_dimensions(match):
    tag = match[0]
    source = re.search(r'\ssrc="([^"]+)"', tag)
    size = DIMENSIONS.get(html.unescape(source[1])) if source else None
    if not size or re.search(r'\s(?:width|height)="', tag):
        return tag
    return tag.replace('<img ', f'<img width="{size[0]}" height="{size[1]}" ', 1)


def enrich_all(root, pages):
    # Collapse the existing case summary before its gallery can paint. Without
    # JavaScript the full description remains readable and the toggle stays hidden.
    script = root / 'assets/site/v2-pages.js'
    source = script.read_text()
    start = source.index('/* Case studies: the info card')
    end = source.index('/* About: service image slider.', start)
    summary = source[start:end].rstrip()
    script.write_text(source[:start] + source[end:])

    result = {}
    for slug, page in pages.items():
        page = re.sub(r'<a class="pill__item[^"]*\bis-active\b[^"]*"(?= href=)', r'\g<0> aria-current="page"', page)
        page = page.replace('href="#" aria-disabled="true"', 'href="#" aria-disabled="true" tabindex="-1"')
        if slug in ('', 'about', 'services'):
            page = re.sub(r'<img\b[^>]*>', add_dimensions, page)
        if slug == '':
            for source in ('/assets/site/img/gallery-walk-with-me-poster.webp',
                           '/assets/site/img/service-3d-re-mind-toolkit.webp'):
                page = replace(page, f'src="{source}"', f'src="{source}" loading="lazy"')
        if 'class="ibtn info__more"' in page:
            page = replace(page, '</aside>', f'  <script>\n{summary}\n  </script>\n      </aside>')
        result[slug] = page
    return result
