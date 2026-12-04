"""Use the approved showcase originals from Sanity, retaining the existing layout and controls."""
import html
import json
import math
import re
from pathlib import Path

MEDIA = json.loads(Path(__file__).with_name('showcase-media.json').read_text())

def enrich(page):
    match = re.search(r'<section class="showcase".*?</section>', page, re.S)
    assert match, 'Expected one homepage showcase'
    section = match[0]
    for item in MEDIA:
        pattern = rf'<a class="slide\b[^>]*href="/{re.escape(item["slug"])}/".*?</a>'
        block_match = re.search(pattern, section, re.S)
        assert block_match, f'Missing showcase slide: {item["slug"]}'
        block = block_match[0]
        width, height, url = item['width'], item['height'], item['url']
        widths = sorted({min(w, width) for w in (960, 1440, 1920, 2560, 3840, 4800, width)})
        source = lambda w: f'{url}?w={w}&auto=format&q=90'
        srcset = ', '.join(f'{source(w)} {w}w' for w in widths)
        # On phones object-fit:cover fills a 4:5 frame from a landscape original.
        sizes = f'(max-width: 899px) {max(100, math.ceil(125 * width / height))}vw, 112vw'
        image = re.search(r'<img\b[^>]*>', block)[0]
        new_image = re.sub(r'src="[^"]+"', f'src="{html.escape(source(min(1920, width)))}"', image)
        new_image = re.sub(r'width="\d+"', f'width="{width}"', new_image)
        new_image = re.sub(r'height="\d+"', f'height="{height}"', new_image)
        new_image = new_image.replace('<img ', f'<img srcset="{html.escape(srcset)}" sizes="{sizes}" ', 1)
        block = block.replace(image, new_image, 1)
        thumbnail = f'{url}?w=120&h=120&fit=crop&auto=format&q=85'
        block = re.sub(r'data-thumb="[^"]+"', f'data-thumb="{html.escape(thumbnail)}"', block, count=1)
        if 'video' in item:
            old = item['video']['old_url']
            assert block.count(old) == 1, f'Missing showcase video: {old}'
            block = block.replace(old, item['video']['url'])
        section = section.replace(block_match[0], block, 1)
    assert len(MEDIA) == 9 and section.count('srcset=') == 9
    assert '/assets/site/img/' not in section and '/media/videos/' not in section
    return page.replace(match[0], section, 1)
