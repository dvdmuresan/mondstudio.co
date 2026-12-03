"""Pages that have no v2 original, assembled in the v2 system from the existing production copy.
All wording and facts are read from the pinned production commit; nothing is written here by hand."""
import html, json, re, subprocess
from pathlib import Path

ORIGIN = 'https://www.mondstudio.co'
BASE = json.loads(Path(__file__).with_name('publication.json').read_text())['baseline']

def production(root, path):
    return subprocess.run(['git', '-C', str(root), 'show', BASE + ':' + path], capture_output=True, text=True, check=True).stdout

def meta(src, pattern):
    return re.search(pattern, src, re.S)[1]

def head(shell, src, slug, css=None):
    title = meta(src, r'<title>(.*?)</title>')
    desc = meta(src, r'<meta name="description" content="(.*?)"')
    image = meta(src, r'<meta property="og:image" content="(.*?)"')
    url = f'{ORIGIN}/{slug}/'
    page = shell
    page = re.sub(r'<title>.*?</title>', lambda m: f'<title>{title}</title>', page, count=1, flags=re.S)
    for attr, value in (('name="description"', desc), ('property="og:title"', title), ('property="og:description"', desc),
                        ('name="twitter:title"', title), ('name="twitter:description"', desc), ('property="og:url"', url)):
        page = re.sub(rf'(<meta {attr} content=")[^"]*(")', lambda m: m[1] + value + m[2], page, count=1)
    page = re.sub(r'(<link rel="canonical" href=")[^"]*(")', lambda m: m[1] + url + m[2], page, count=1)
    page = re.sub(r'\s*<meta property="og:image"[^>]*>', '', page)
    page = page.replace('<meta name="twitter:card"', f'<meta property="og:image" content="{image}" />\n  <meta name="twitter:card"', 1)
    if css:
        page = page.replace('<link rel="preload" as="image"', f'<link rel="stylesheet" href="{css}" />\n  <link rel="preload" as="image"', 1)
    return page

def main_content(page, body):
    start, end = page.index('<main'), page.index('</main>') + len('</main>')
    return page[:start] + '<main>\n' + body + '\n  </main>' + page[end:]

def megamontaj(root, shell):
    src = production(root, 'megamontaj/index.html')
    figures = re.findall(r'<figure[^>]*>\s*(<(?:video|img)\b.*?(?:</video>|/>))\s*</figure>', src, re.S)
    assert len(figures) == 15, f'megamontaj: expected 15 media, found {len(figures)}'
    def figure(tag, eager=False):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        ratio = f'{int(a["width"]) / int(a["height"]):.4f}'
        if tag.startswith('<video'):
            inner = (f'<video data-src="{a["data-src"]}" poster="{a["poster"]}" muted loop playsinline preload="none" data-autoplay '
                     f'aria-label="{a["aria-label"]}" width="{a["width"]}" height="{a["height"]}"></video>')
        else:
            inner = (f'<img src="{a["src"]}" srcset="{a["srcset"]}" sizes="(max-width: 899px) 100vw, 60vw" alt="{a["alt"]}" '
                     f'width="{a["width"]}" height="{a["height"]}" loading="{"eager" if eager else "lazy"}" decoding="async" />')
        return f'<figure class="media" style="--ar:{ratio}" data-reveal="mask">{inner}</figure>'
    f = figures
    # production order, regrouped for the two-column v2 grid (rows listed by production index)
    layout = [(0,), (1,), (2, 3), (5,), (4, 6), (7, 8), (10,), (9, 11), (12, 13), (14,)]
    shots = []
    for i, row in enumerate(layout):
        if len(row) == 1:
            solo = ' shots__solo' if row[0] == 14 else ''
            shots.append(f'        <div class="shots__full{solo}">{figure(f[row[0]], i == 0)}</div>')
        else:
            shots += [f'        <div class="shots__col">\n          {figure(f[n])}\n        </div>' for n in row]
    assert sorted(n for row in layout for n in row) == list(range(15))
    facts = re.findall(r'<dt>(.*?):</dt>\s*<dd>(.*?)</dd>', src, re.S)
    texts = re.findall(r'<h2 class="case-project-nav__label"[^>]*>(.*?)</h2>\s*<p[^>]*>(.*?)</p>', src, re.S)
    credits = re.findall(r'<dt class="case-credit-label">(.*?)</dt>\s*<dd>(.*?)</dd>', src, re.S)
    clean = lambda s: re.sub(r'\s+', ' ', re.sub(r'<br[^>]*>', ' ', s)).strip()
    info = ''.join(f'<div><dt>{k}</dt><dd>{clean(v)}</dd></div>' for k, v in facts)
    copy = ''.join(f'\n      <h2 class="cs-text__label">{k}</h2>\n      <p class="cs-text__body">{clean(v)}</p>' for k, v in texts)
    cred = ''.join(f'<dt>{clean(k)}</dt><dd>{clean(v)}</dd>' for k, v in credits)
    title = meta(src, r'<h1[^>]*>(.*?)</h1>')
    body = f'''    <div class="project">
      <aside class="info" aria-label="Project information">
        <div class="info__top"><a class="ibtn" href="/work/">← All work</a></div>
        <h1 class="info__title"><span>{title}</span></h1>
        <dl class="info__meta">{info}</dl>
        <div class="info__body">
          <div class="info__text" id="info-text">{copy}
      <h2 class="cs-text__label">Credits</h2>
      <dl class="cs-credits">{cred}</dl>
          </div>
          <button class="ibtn info__more" type="button" aria-expanded="false" aria-controls="info-text" aria-label="Show full description" hidden>+</button>
        </div>
      </aside>
      <section class="shots" aria-label="{title} images">
{chr(10).join(shots)}
      </section>
    </div>
    <nav class="project-pager" aria-label="More projects"><a class="project-pager__prev" href="/dream-ville-software/"><span>Previous project</span><b>← Dream Ville Software</b></a><a class="project-pager__next" href="/maier-jewelry/"><span>Next project</span><b>Maier Jewelry →</b></a></nav>'''
    return main_content(head(shell, src, 'megamontaj'), body)

def visual_identity(root, shell):
    src = production(root, 'visual-identity-art-direction/index.html')
    main = src[src.index('<main'):src.index('</main>')]
    def block(cls):
        return re.search(rf'<(section|div) class="{cls}"[^>]*>(.*?)\n    </\1>', main, re.S)[2]
    hero, work, approach, contact = block('service-hero'), block('service-work'), block('service-approach'), block('service-contact')
    disciplines = re.findall(r'<section id="([\w-]+)"[^>]*>\s*<p class="service-eyebrow">(.*?)</p>\s*<h2[^>]*>(.*?)</h2>\s*<p>(.*?)</p>', main, re.S)
    projects = re.findall(r'<a class="service-project__link" href="(.*?)">\s*<div class="service-project__image">(<img.*?/>)</div>\s*<h3>(.*?)</h3>\s*<p>(.*?)</p>', work, re.S)
    assert len(disciplines) == 2 and len(projects) == 3
    eyebrow = meta(hero, r'<p class="service-eyebrow">(.*?)</p>')
    h1 = meta(hero, r'<h1[^>]*>(.*?)</h1>')
    intro = ''.join(f'<p>{p}</p>' for p in re.findall(r'<p>(.*?)</p>', hero, re.S))
    cards = ''.join(f'\n      <section class="vi-card" id="{i}"><p class="label">{e}</p><h2 class="vi-title">{t}</h2><p>{p}</p></section>' for i, e, t, p in disciplines)
    def project(href, img, name, text):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', img))
        return (f'\n        <a class="vi-project" href="{href}"><figure class="media"><img src="{a["src"]}" srcset="{a["srcset"]}" '
                f'sizes="(max-width: 899px) 100vw, 33vw" alt="{a["alt"]}" width="{a["width"]}" height="{a["height"]}" loading="lazy" decoding="async" /></figure>'
                f'<h3>{name}</h3><p>{text}</p><span class="vi-more">View project →</span></a>')
    work_title = meta(work, r'<h2[^>]*>(.*?)</h2>')
    ap_title = meta(approach, r'<h2[^>]*>(.*?)</h2>')
    ap = ''.join(f'<p>{p}</p>' for p in re.findall(r'<p>(.*?)</p>', approach, re.S))
    co_title = meta(contact, r'<h2[^>]*>(.*?)</h2>')
    co = meta(contact, r'<p>(.*?)</p>')
    body = f'''    <header class="vi-top wrap">
      <div><p class="label">{eyebrow}</p><h1 class="vi-h1">{h1}</h1></div>
      <div class="vi-text">{intro}</div>
    </header>
    <div class="wrap vi-cards">{cards}
    </div>
    <section class="wrap vi-section" aria-labelledby="vi-work"><h2 class="vi-title" id="vi-work">{work_title}</h2>
      <div class="vi-projects">{''.join(project(*p) for p in projects)}
      </div>
    </section>
    <section class="wrap vi-section vi-split"><h2 class="vi-title">{ap_title}</h2><div class="vi-text">{ap}</div></section>
    <section class="wrap vi-section vi-split"><h2 class="vi-title">{co_title}</h2><div class="vi-text"><p>{co}</p>
      <p class="vi-actions"><a class="btn" href="/start-a-project/">Start a project →</a><a class="btn" href="https://cal.eu/mondstudio">Book a call →</a></p></div></section>'''
    (root / 'assets/site/v2-vi.css').write_text('''/* /visual-identity-art-direction/ — new v2 adaptation, pending owner review. Uses v2 tokens only. */
.page--vi .vi-top { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: calc(32 * var(--u)); padding-top: calc(var(--bar-top) + var(--bar-h) + 80px); }
.page--vi .vi-top > * { border-top: 1px solid var(--grey); padding-top: 18px; }
.vi-h1 { margin: 10px 0 0; font-family: var(--font-display); font-size: var(--t-xl); line-height: var(--lh-xl); font-weight: 600; letter-spacing: var(--track-head); }
.vi-title { margin: 0; font-family: var(--font-display); font-size: var(--t-l); line-height: var(--lh-l); font-weight: 600; letter-spacing: var(--track-head); }
.vi-text { font-size: var(--t-m); line-height: var(--lh-m); }
.vi-text p { margin: 0; }
.vi-text p + p { margin-top: 16px; }
.vi-cards { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; margin-top: 80px; }
.vi-card { padding: 24px; border-radius: var(--radius); background: #e2eefe; color: #0c0c0d; font-size: var(--t-m); line-height: var(--lh-m); }
.vi-card .vi-title { margin: 10px 0 40px; }
.vi-card p { margin: 0; }
.vi-card .label { color: inherit; }
.vi-section { margin-top: 80px; }
.vi-projects { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; margin-top: 24px; }
.vi-project .media { aspect-ratio: 4 / 3; width: 100%; margin: 0; overflow: hidden; border-radius: var(--radius); }
.vi-project .media img { width: 100%; height: 100%; object-fit: cover; }
.vi-project h3 { margin: 14px 0 4px; font-size: var(--t-m); line-height: var(--lh-m); }
.vi-project p { margin: 0 0 8px; color: var(--ink-2); font-size: var(--t-s); line-height: var(--lh-s); }
.vi-more { font-size: var(--t-s); text-decoration: underline; text-underline-offset: 3px; }
.vi-split { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: calc(32 * var(--u)); border-top: 1px solid var(--grey); padding-top: 18px; }
.vi-text .vi-actions { display: flex; flex-wrap: wrap; gap: 4px; margin-top: 24px; }
@media (max-width: 899px) {
  .page--vi .vi-top, .vi-cards, .vi-projects, .vi-split { grid-template-columns: 1fr; }
  .page--vi .vi-top { padding-top: calc(var(--bar-top) + var(--bar-h) + 48px); }
  .vi-cards, .vi-section { margin-top: 56px; }
  .vi-projects { gap: 32px; }
}
''')
    page = head(shell, src, 'visual-identity-art-direction', '/assets/site/v2-vi.css')
    page = page.replace('class="page page--services"', 'class="page page--services page--vi"', 1)
    return main_content(page, body)

def not_found(root, shell):
    src = production(root, '404.html')
    heading = meta(src, r'<h1>(.*?)</h1>')
    back = meta(src, r'<a href="/">(.*?)</a>')
    page = shell
    page = re.sub(r'<title>.*?</title>', lambda m: f"<title>{meta(src, r'<title>(.*?)</title>')}</title>", page, count=1, flags=re.S)
    page = re.sub(r'\s*<(?:meta (?:name="(?:description|twitter:[\w:]+)"|property="og:[\w:]+")|link rel="canonical")[^>]*>', '', page)
    page = re.sub(r'<meta name="robots"[^>]*>', '<meta name="robots" content="noindex, follow" />', page, count=1)
    page = page.replace(' is-active"', '"').replace('class="page page--services"', 'class="page page--404"', 1)
    page = page.replace('<link rel="preload" as="image"', '<style>.page--404 .nf { padding-top: calc(var(--bar-top) + var(--bar-h) + 80px); min-height: 60vh; }\n    .page--404 .nf h1 { margin: 0 0 24px; font-family: var(--font-display); font-size: var(--t-2xl); line-height: var(--lh-2xl); font-weight: 600; }</style>\n  <link rel="preload" as="image"', 1)
    return main_content(page, f'    <section class="wrap nf"><h1>{heading}</h1><a class="btn" href="/">{back}</a></section>')
