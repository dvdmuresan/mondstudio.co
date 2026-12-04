"""Phase 06 final closure: approved privacy wording, contrast, footer targets, placeholders, address."""
import html
import json
import re
import hashlib
import shutil
from pathlib import Path

CONFIG = json.loads(Path(__file__).with_name('phase06.json').read_text())
STREET = 'Calea Dorobanților 38'
POSTCODE = '400394'  # confirmed by the owner, 3 December 2026
# Phones: v2.js (deferred) swaps the header for logo + menu button. Until it has run, the
# first painted frame of a new page showed the desktop tabs, so draw the final header at once.
# Home, first selected project (desktop): one big image and one smaller, aligned to the top.
LEAD_CSS = """
@media (min-width: 900px) {
  .features .feature--lead { --c1: 1.7fr; --c2: .55fr; }
  .features .feature--lead .feature__media .media:last-child { height: calc(max(300px, 30.5vw) * .6); }
}
"""
MOBILE_NAV_CSS = """
html body .mond-consent { font-weight: 500; }
@media (max-width: 899px) {
  .mnav .bar:not(.has-menu) { position: fixed !important; top: 20px; height: 41px; padding: 0 10px; transform: none !important; grid-template-columns: 1fr auto; }
  .mnav .bar:not(.has-menu)::before { content: none !important; }
  .mnav .bar:not(.has-menu) > .pill, .mnav .bar:not(.has-menu) > .bar__contact { display: none; }
  .mnav .bar:not(.has-menu) .bar__brand img { width: auto; min-width: 0; height: 23px; max-width: calc(100vw - 128px); object-fit: contain; object-position: left; }
  .mnav .bar:not(.has-menu)::after { content: ":"; box-sizing: border-box; grid-column: 2; align-self: center; display: flex; align-items: center; justify-content: center; width: 50px; height: 41px; padding-bottom: 6px; border-radius: 8px; background: rgba(212, 212, 212, .35); -webkit-backdrop-filter: blur(18px); backdrop-filter: blur(18px); color: #0c0c0d; font: 800 28px/1 "Mona Sans", sans-serif; }
  .mnav .page--about .bar:not(.has-menu)::after { background: rgba(255, 255, 255, .2); color: #fff; }
  .pt.mnav .bar:not(.has-menu)::after { background: rgba(255, 255, 255, .6); color: #0c0c0d; }
  /* open menu: sentence case, 31.2px (26px + 20%), line height a little above auto, and the two dots centred in the button */
  .menu { gap: 6px; }
  .menu a { font-size: 31.2px; font-weight: 400; line-height: 1.35; letter-spacing: 0; }
  .menu-open .menu-toggle span { transform: rotate(90deg) translateY(-3px); }
}
"""
MOBILE_NAV_JS = """  root.classList.add('mnav'); // dropped again if v2.js never builds the menu
  window.addEventListener('load', () => { if (!document.querySelector('.bar.has-menu')) root.classList.remove('mnav'); });
"""
# Phones: the contact card opens in the middle of the screen, over a 70% black veil, with a close button.
CONTACT_PATCHES = (
    # the card is only as wide as its two buttons, so both side gaps are equal; wrapped buttons fill the row
    ("    .ccard__book.ccard__start:hover { background: #fff; color: #0c0c0d; }\n",
     """    .ccard__book.ccard__start:hover { background: #fff; color: #0c0c0d; }
    .ccard.ccard { width: max-content; max-width: calc(100vw - 20px); }
    .ccard .ccard__book { flex: 1 1 auto; justify-content: center; }
"""),
    ("    .ccard[hidden] { display: none; }\n",
     """    .ccard[hidden] { display: none; }
    .ccard-veil, .ccard__close { display: none; }
    @media (max-width: 899px) {
      .ccard-veil { display: block; position: fixed; inset: 0; z-index: 59; background: rgba(0, 0, 0, .7); touch-action: none; }
      .ccard-veil[hidden] { display: none; }
      .ccard { top: 50% !important; right: auto !important; bottom: auto !important; left: 50% !important; translate: -50% -50%; max-height: calc(100svh - 40px) !important; transform-origin: center !important; }
      .ccard__close { display: flex; align-items: center; justify-content: center; position: absolute; top: 10px; right: 10px; width: 44px; height: 44px; padding: 0; border: 0; border-radius: 8px; background: #0c0c0d; color: #fff; font: 500 26px/1 var(--font); cursor: pointer; }
    }
"""),
    ('  card.innerHTML = `\n',
     '  card.innerHTML = `\n    <button type="button" class="ccard__close" aria-label="Close contact">&times;</button>\n'),
    ("  document.body.appendChild(card);\n",
     """  const veil = document.createElement('div');
  veil.className = 'ccard-veil';
  veil.setAttribute('aria-hidden', 'true');
  veil.hidden = true;
  document.body.appendChild(veil);
  document.body.appendChild(card);
"""),
    ("    trigger = null;\n    t.setAttribute('aria-expanded', 'false');\n",
     "    trigger = null;\n    veil.hidden = true;\n    t.setAttribute('aria-expanded', 'false');\n"),
    ("    card.hidden = false;\n    const up",
     "    card.hidden = false;\n    veil.hidden = false;\n    const up"),
    ("  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') close(true); });\n",
     """  card.querySelector('.ccard__close').addEventListener('click', () => close(true));
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') close(true);
    if (e.key !== 'Tab' || !trigger || !veil.getClientRects().length) return; // keep focus on the card over the veil
    const items = [...card.querySelectorAll('button, a[href]')];
    const at = items.indexOf(document.activeElement);
    const next = e.shiftKey ? (at <= 0 ? items.length - 1 : at - 1) : (at + 1) % items.length;
    e.preventDefault();
    items[next].focus();
  });
"""),
)
MENU_LABELS = (
    ("add('WORK',", "add('Work',"), ("add('SERVICES',", "add('Services',"), ("add('ABOUT',", "add('About',"),
    ("add('CONTACT',", "add('Contact',"), ('add("LET\'S TALK",', 'add("Let\'s talk",'),
)
# The thinner mobile menu needs Stack Sans Text 400; the consent text stays at 500 as it rendered before.
FONT_WEIGHTS = ('family=Stack+Sans+Text:wght@500;600', 'family=Stack+Sans+Text:wght@400;500;600')
GOOGLE_FONTS_PRIVACY = ('<a href="https://developers.google.com/fonts/faq/privacy" rel="noopener noreferrer" '
                        'target="_blank">Google Fonts privacy information</a>')
MAPS_OLD = 'q=Dorobantilor+38,+Cluj-Napoca'
MAPS = 'q=Calea+Doroban%C8%9Bilor+38,+Cluj-Napoca'
CLARITY_LINK = ('<a href="https://www.microsoft.com/privacy/privacystatement" rel="noopener noreferrer" '
                'target="_blank">Microsoft\'s privacy statement</a>')
# (start of the replaced paragraph, approved replacement)
PRIVACY = (
    ('Microsoft Clarity provides heatmaps',
     'Microsoft Clarity provides heatmaps and session recordings to help us understand how visitors use the website. '
     'It loads only after you allow Analytics. Clarity is not loaded on the Start a Project or Page Not Found pages. '
     'If you turn Analytics off after Clarity has loaded, the site sends Microsoft a denied storage signal, asks Clarity '
     'to stop recording and reloads the page when it can retain your updated choice. Clarity stays off while Analytics '
     f'is disabled. See {CLARITY_LINK}.'),
    ('The website does not currently use Google Ads',
     'The website does not currently use Google Ads conversion tracking, remarketing tags, Meta Pixel or other marketing pixels.'),
    ('Google Analytics and Microsoft Clarity may set',
     'Google Analytics and Microsoft Clarity may set analytics cookies after you allow Analytics. When Clarity loads, it '
     'also receives your separate Advertising storage preference. Allowing Advertising on its own does not load either '
     'analytics service. The website does not use advertising pixels.'),
    ('Cookie Settings at the bottom',
     'Use Cookie Settings in the footer of any main website page, including the Page Not Found page, to change your '
     'optional privacy preferences. Your choice is stored in local storage in this browser until you change it or clear '
     'the stored website data. Turning Analytics off stops new MOND:STUDIO analytics events and disables Google Analytics '
     'collection on the current page. Cookies already stored in your browser may remain.'),
    ('The website loads fonts from Adobe Fonts',
     'The website uses Google Fonts and locally hosted fonts. When externally hosted font resources are requested from '
     'Google Fonts, your browser connects to Google\'s servers and transmits technical connection information, including '
     'your IP address. Locally hosted fonts are served directly from our website. You can learn more in the '
     f'{GOOGLE_FONTS_PRIVACY}.'),
)
FOOTER_CSS = '''
/* Phase 06: each stacked footer control gets its own 24px target */
.foot__nav > a, .foot__legal > a, .foot__legal > #mond-consent-open:not([hidden]) { display: inline-flex; align-items: center; min-height: 24px; }
'''
ABOUT_CSS = '''
.about-block { color: var(--ink); }
/* Phones: the opening text in the same size as the longer texts below it */
@media (max-width: 899px) { .about-block { font-size: var(--t-l); line-height: var(--lh-l); } }
'''


def replace(text, old, new, count=1):
    assert text.count(old) == count, f'Phase 06 expected {count} source match(es): {old[:80]}'
    return text.replace(old, new)


def privacy(page):
    for start, new in PRIVACY:
        page, found = re.subn(rf'<p>{re.escape(start)}.*?</p>', lambda m: f'<p>{new}</p>', page, flags=re.S)
        assert found == 1, f'Phase 06 privacy paragraph not found exactly once: {start}'
    return page


def footer_links(page):
    for label, url in CONFIG['footer_links'].items():
        pattern = rf'(?:[ \t]*<!--(?:(?!-->).)*-->\n)?([ \t]*)<a href="#"[^>]*>{label}</a>\n'
        new = (lambda m: f'{m[1]}<a href="{html.escape(url)}" target="_blank" rel="noopener">{label}</a>\n') if url else ''
        page, found = re.subn(pattern, new, page)
        assert found == 1, f'Phase 06 expected one {label} placeholder'
    return page


# Home, selected work: Megamontaj replaces Dream Ville and RE:MIND shows the owner's two photographs (4 December 2026).
SANITY = 'https://cdn.sanity.io/images/sij01e0v/production/'
MEGA = f"""<article class="feature feature--pair">
        <div class="feature__media">
          <a class="media media--logo" href="/megamontaj/" data-reveal="mask" aria-label="Megamontaj"><img src="/assets/images/posters/megamontaj/brand-motion.jpg" alt="Megamontaj animated brand symbol and wordmark" loading="lazy" /><video data-src="https://cdn.sanity.io/files/sij01e0v/production/8b8fd787f1d95405902c03e023ded9c06d171b12.mp4" muted loop playsinline preload="none" data-autoplay aria-hidden="true"></video></a>
          <a class="media" href="/megamontaj/" data-reveal="mask" tabindex="-1" aria-hidden="true"><img src="{SANITY}e504d3497507104b0b9e15ce736c85e71845a08d-2400x3000.jpg?w=1200&amp;auto=format&amp;q=85" alt="Black Megamontaj business cards with a white wordmark" loading="lazy" /></a>
        </div>
        <div class="feature__info">
          <h2 class="feature__title" data-reveal="up"><a href="/megamontaj/">Megamontaj</a></h2>
          <div class="feature__foot">
            <p class="feature__desc" data-reveal="up">Megamontaj is a construction company based in Târgu Mureș, Romania. The project brings rebranding and web development into a single visual system.</p>
            <a class="feature__meta" href="/megamontaj/" data-reveal="up">
              <img class="feature__picto" src="{SANITY}7786e0a859f720253c6d542455f23060cee218ae-1080x1349.jpg?w=120&amp;h=120&amp;fit=crop&amp;auto=format" alt="Megamontaj M symbol" width="40" height="40" loading="lazy" />
              <span><span class="feature__motto">Rebranding &amp; Web Development</span><span class="feature__tags">2026, Construction</span></span>
            </a>
          </div>
        </div>
      </article>"""
REMIND_DIR = '/assets/site/media/media/images/re-mind/'
REMIND_SWAPS = (
    (rf'src="{REMIND_DIR}re-mind-modular-card-boxes-and-lids.webp"[^>]*?height="1601"',
     'src="/assets/site/img/home-re-mind-calendar.webp" alt="RE:MIND cardboard calendar with blue hanging straps" width="1800" height="1303"'),
    (rf'src="{REMIND_DIR}re-mind-card-box-interaction.webp"[^>]*?height="2400"',
     f'src="{REMIND_DIR}re-mind-reflection-toolkit-overview.webp" srcset="{REMIND_DIR}re-mind-reflection-toolkit-overview-mobile.webp 900w, {REMIND_DIR}re-mind-reflection-toolkit-overview.webp 2000w" sizes="(min-width: 900px) 30vw, 50vw" alt="RE:MIND toolkit parts, calendar, boxes and cards laid out" width="2000" height="2000"'),
)
HOME_CSS = """
.features .feature--wide { --c1: 1.35fr; --c2: 1fr; --a1: 6 / 5; --a2: 8 / 9; }
"""



# Home, Megamontaj: the left media is the animated logo. The film is 16:9, so it is
# contained on its own red rather than cropped to the near-square pane.
LOGO_CSS = """
.features .media--logo { background: #c40004; }
.features .media--logo img, .features .media--logo video { object-fit: contain; }
.features .media--logo:has(video.is-playing) img { opacity: 0; } /* the darker poster would show as a hairline */
"""

# Home opens on the hero film alone; the header then arrives. Skipped for reduced motion, for page
# transitions (the header stays on top of the sheet) and as soon as the visitor scrolls or tabs.
HERO_INTRO = """<script>
    (() => {
      const root = document.documentElement;
      if (root.dataset.arriving || matchMedia('(prefers-reduced-motion: reduce)').matches || !Element.prototype.animate) return;
      root.classList.add('hero-intro');
      let done = false, timer;
      const show = (animate) => {
        if (done) return;
        done = true; clearTimeout(timer);
        const bar = document.querySelector('.bar');
        root.classList.remove('hero-intro');
        if (!bar || !animate) return;
        const phone = matchMedia('(max-width: 899px)').matches;
        [...bar.children].forEach((el, i) => el.animate(
          [{ opacity: 0, translate: `0 ${phone ? -18 : 28}px` }, { opacity: 1, translate: '0 0' }],
          { duration: 900, delay: i * 110, easing: 'cubic-bezier(.23, 1, .32, 1)', fill: 'backwards' }));
      };
      const wait = (ms) => { clearTimeout(timer); timer = setTimeout(() => show(true), ms); };
      addEventListener('DOMContentLoaded', () => {
        if (scrollY > 10) return show(false);
        const video = document.querySelector('.hero__video');
        wait(2600); // never wait long for a slow film
        if (!video) return;
        if (!video.paused && video.currentTime > 0) wait(1100);
        else video.addEventListener('playing', () => wait(1100), { once: true });
      });
      addEventListener('scroll', () => { if (scrollY > 10) show(true); }, { passive: true });
      addEventListener('keydown', (e) => { if (e.key === 'Tab') show(false); });
      setTimeout(() => show(false), 5000);
    })();
  </script>
"""
INTRO_CSS = """
.hero-intro .bar > *, .hero-intro .bar::after { opacity: 0; pointer-events: none; }
"""

# Home services: the image is exactly as tall as the list (cap height of the first name to the
# baseline of the last), and the label and description sit on those same two edges.
SERVICES_CSS = """
@media (min-width: 900px) {
  .services__card { position: relative; align-self: stretch; padding: 0; }
  .services__card .media { position: absolute; inset: calc(13 * var(--u)) 0 0; height: auto; aspect-ratio: auto; }
  .services__list { align-self: start; }
  .services__list li:first-child button { text-box: trim-start cap alphabetic; }
  .services__list li:last-child button { text-box: trim-end cap alphabetic; }
  .services__label { text-box: trim-start cap alphabetic; }
  /* "start a project": on narrower desktops each sentence may wrap instead of running under the film */
  .cta__body .cta__text span { white-space: normal; }
}
@media (min-width: 900px) and (max-width: 1199px) {
  .cta__body { padding-left: 16px; padding-right: 16px; }
  .cta__body .cta__text { font-size: 13px; }
}
"""

# Desktop home: a little more air between the selected projects and between sections.
SPACING_CSS = """
@media (min-width: 900px) {
  .features { gap: calc(150 * var(--u)); margin-top: calc(140 * var(--u)); }
  .showcase { margin-top: calc(184 * var(--u)); }
  .services { margin-top: calc(210 * var(--u)); }
  .cta-row { margin-top: calc(184 * var(--u)); }
}
"""

# Home: the last section sits one page gutter above the footer. Phones: intro closer to the film with a
# smaller, tighter subtitle; selected work reads title, description, images, motto and year.
CLOSE_CSS = """
body:has(main > .cta-row:last-child) .foot { margin-top: var(--gutter); }
@media (max-width: 899px) {
  /* intro: headline and studio text run on as one paragraph */
  .intro-row { display: block; margin: 22px var(--g) 0; font-family: var(--font-display); font-size: var(--t-m); line-height: 20px; font-weight: 500; letter-spacing: var(--track-head); color: var(--ink); }
  .intro-row .intro, .intro-row .intro-sub { display: inline; width: auto; max-width: none; margin: 0; font: inherit; letter-spacing: inherit; color: inherit; text-wrap: wrap; text-box: normal; }
  .intro-row .intro .line, .intro-row .intro .line > span { display: inline; margin: 0; padding: 0; color: inherit; text-box: normal; }
  .features { margin-top: 112px; }
  /* selected work: title, motto, images, description */
  .features .feature, .features .feature:nth-child(even) { grid-template-areas: "title title" "motto motto" "m1 m2" "desc desc"; row-gap: 0; }
  .features .feature__info, .features .feature__foot, .features .feature__meta, .features .feature__meta > span { display: contents; }
  .features .feature__picto, .features .feature__tags { display: none; }
  .features .feature__title, .features .feature__motto { font-family: var(--font-display); font-size: var(--t-m); line-height: 18px; font-weight: 500; letter-spacing: var(--track-head); text-box: normal; }
  .features .feature__title { grid-area: title; margin: 0; }
  .features .feature__motto { grid-area: motto; margin: 0 0 18px; color: var(--muted-3); }
  .features .feature__desc { grid-area: desc; margin: 14px 0 0; }
  /* services: names only, all in black */
  .services { grid-template-areas: "label" "list" "card"; }
  .services .services__desc { display: none; }
  .services .services__list button { color: var(--black); }
}
"""

def home_features(page):
    page, found = re.subn(r'<article class="feature feature--pair">.*?</article>', lambda m: MEGA, page, flags=re.S)
    assert found == 1, 'Phase 06 expected one paired feature on the home page'
    for pattern, new in REMIND_SWAPS:
        page, found = re.subn(pattern, lambda m: new, page, flags=re.S)
        assert found == 1, f'Phase 06 expected one RE:MIND home image: {pattern}'
    return page


def enrich_all(root, pages):
    assets = root / 'assets/site'
    for name, css in (('v2.css', FOOTER_CSS), ('v2-pages.css', ABOUT_CSS)):
        with (assets / name).open('a') as handle:
            handle.write(css)
    with (assets / 'v2.css').open('a') as handle:
        handle.write(MOBILE_NAV_CSS)
        handle.write(LEAD_CSS)
        handle.write(HOME_CSS)
        handle.write(LOGO_CSS)
        handle.write(INTRO_CSS)
        handle.write(SERVICES_CSS)
        handle.write(SPACING_CSS)
        handle.write(CLOSE_CSS)
    shutil.copyfile(Path(__file__).with_name('phase06-assets') / 'home-re-mind-calendar.webp', assets / 'img/home-re-mind-calendar.webp')
    transition = assets / 'v2-transition.js'
    anchor = "  const root = document.documentElement;\n"
    transition.write_text(replace(transition.read_text(), anchor, anchor + MOBILE_NAV_JS))
    player = assets / 'v2.js'
    menu_source = player.read_text()
    for old_label, new_label in MENU_LABELS:
        menu_source = replace(menu_source, old_label, new_label)
    player.write_text(menu_source)
    contact = assets / 'v2-contact.js'
    source = replace(contact.read_text(), MAPS_OLD, MAPS)
    source = replace(source, 'Cluj-Napoca, Romania<br>Calea Dorobantilor<br>Nr. 38', f'{STREET}<br>Cluj-Napoca, Romania')
    for anchor_text, new_text in CONTACT_PATCHES:
        source = replace(source, anchor_text, new_text)
    contact.write_text(source)
    import seo_extras
    seo_extras.prepare(root)
    # New stylesheet address whenever its content changes, so browsers never mix new pages with old CSS.
    versions = {name: hashlib.sha256((assets / name).read_bytes()).hexdigest()[:10] for name in ('v2.css', 'v2-pages.css', 'v2-contact.js')}
    result = {}
    for slug, page in pages.items():
        page = footer_links(page)
        page = replace(page, *FONT_WEIGHTS)
        # No flash of the fallback font on a new page: wait for the webfont (max 3 s) before painting text.
        page = replace(page, 'wght@400;500;600&display=swap', 'wght@400;500;600&display=block')
        if 'class="feature feature--pair"' in page:
            page = home_features(page)
            page = replace(page, '</head>', HERO_INTRO + '</head>')
        page = replace(page, MAPS_OLD, MAPS)
        page = replace(page, '>Dorobantilor 38<br />Cluj-Napoca', f'>{STREET}<br />Cluj-Napoca')
        if slug == '':
            import showcase_media
            page = showcase_media.enrich(page)
            # Use the same reel's original Sanity file, without the compressed local derivative.
            page = replace(page, '/assets/site/media/media/videos/home/mond-studio-branding-design-showreel-hero.mp4', 'https://cdn.sanity.io/files/sij01e0v/production/dcaef7881e975c21a4884dc56265e92bf462f756.mp4')
            page = replace(page, 'width="1440" height="810"', 'width="1920" height="1080"')
        if slug == 'about':
            # Owner request: About uses the same light colours as the rest of the site.
            page = replace(page, 'class="page page--about"', 'class="page"')
            page = replace(page, '<p>Dorobanților 38<br />400546', f'<p>{STREET}<br />{POSTCODE}')
        if slug == 'privacy':
            page = privacy(page)
        page = seo_extras.enrich(page, slug)
        for name, version in versions.items():
            page = re.sub(rf'(/assets/site/{re.escape(name)}\?v=)[^"]+', rf'\g<1>{version}', page)
        result[slug] = page
    return result
