"""Phase 06 final closure: approved privacy wording, contrast, footer targets, placeholders, address."""
import html
import json
import re
from pathlib import Path

CONFIG = json.loads(Path(__file__).with_name('phase06.json').read_text())
STREET = 'Calea Dorobanților 38'
POSTCODE = '400394'  # confirmed by the owner, 3 December 2026
# Phones: v2.js (deferred) swaps the header for logo + menu button. Until it has run, the
# first painted frame of a new page showed the desktop tabs, so draw the final header at once.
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
/* Phase 06: approved contrast adjustment (5.06:1 on the About background) */
.page--about .team__role { color: rgba(247, 247, 247, .50); }
/* Owner approved: the two section labels in the existing baby blue */
.page--about #svc-label, .page--about #touch-label { color: var(--accent); }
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


def enrich_all(root, pages):
    assets = root / 'assets/site'
    for name, css in (('v2.css', FOOTER_CSS), ('v2-pages.css', ABOUT_CSS)):
        with (assets / name).open('a') as handle:
            handle.write(css)
    with (assets / 'v2.css').open('a') as handle:
        handle.write(MOBILE_NAV_CSS)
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
    result = {}
    for slug, page in pages.items():
        page = footer_links(page)
        page = replace(page, *FONT_WEIGHTS)
        page = replace(page, MAPS_OLD, MAPS)
        page = replace(page, '>Dorobantilor 38<br />Cluj-Napoca', f'>{STREET}<br />Cluj-Napoca')
        if slug == 'about':
            page = replace(page, '<p>Dorobanților 38<br />400546', f'<p>{STREET}<br />{POSTCODE}')
        if slug == 'privacy':
            page = privacy(page)
        result[slug] = page
    return result
