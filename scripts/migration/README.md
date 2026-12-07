# MOND 2.0 migration build

    python -m pip install -r requirements-build.txt              # once, inside a virtual environment (Pillow==12.3.0)
    python3 scripts/build-site.py --baseline                     # full production rebuild in a temp copy, compared with 3554eeb
    python3 scripts/build-site.py --write                        # controlled write of the rebuilt generated files into the tree
    python3 scripts/verify-build.py                              # reproducibility and safety tests A-J
    python3 scripts/inventory.py --check                         # every file classified in scripts/policy.py
    python3 scripts/make-public-artifact.py --out DIR            # public artifact; then python3 scripts/validate-artifact.py DIR
    python3 scripts/migration/build_v2.py [source]               # raw build into the working tree, always development (noindex); source defaults to _source/
    python3 scripts/check-migration.py [--production | --rebuild [source]]
    python3 scripts/migration/set_indexing.py production         # approved launch commit only
    python3 scripts/release_gate.py --ref <release commit>       # mandatory before deployment

The design source is `_source/v2/` inside this repository (the folder is not published by
GitHub Pages because its name starts with an underscore). Inputs that older builds took from
outside `v2/` are resolved through `dependency-map.json`, which is an input the build reads and never
rewrites. There is no post-build overlay: `scripts/build-site.py --baseline` rebuilds everything
from the sources and must equal the production baseline.

Never hand-edit generated files (pages, 404.html, assets/site/, sitemap.production.xml):
the next build overwrites them and the checks report the difference.

| Generated component | Source of truth |
|---|---|
| Page markup, copy, titles, descriptions | `_source/v2/` |
| Megamontaj, Visual Identity page, 404 wording | `_source/inherited-pages/` (extracted once from production commit b73b412; the build does not read Git), layout in `new_pages.py` |
| CSS, JS, media under `assets/site/` | `v2/` and its external dependencies (`dependency-map.json`) |
| Static Work links | `assets/js/work-taxonomy.js` + `v2-pages.js`, via `prerender_work.js` |
| Open Graph, Twitter, JSON-LD | `seo.py`, facts and attribution in `seo.json`, text read from the pages |
| Share images | sources listed in `seo.json`; record in `share-images.json` (Pillow, pinned in `requirements-build.txt`, is needed for clean builds and `verify-build.py`, and when a source changes) |
| Home feature heading level | `seo.semantics()` |
| Services contextual links, cookie settings, GA4, Clarity and inquiry conversion | `phase04.py` and `phase04/` |
| Responsive CTA, keyboard navigation, media loading and intrinsic image dimensions | `phase05.py`, `phase05-images.json` and the local Mona Sans WOFF2 in `assets/fonts/` |
| Robots values, sitemap | `publication.json`, `set_indexing.py` |
| Edit detection | `build-manifest.json` |

Phase 04 copies its browser assets into `assets/site/phase04/` and adds the success
event to the generated inquiry controller. The production consent-state and Google
consent command modules are reused from their existing paths. Local and staging
origins and development output can render and save preferences, but cannot load
GA4 or Clarity. All of these assets are checked before a local release.

The owner approved Megamontaj, Visual Identity & Art Direction, Custom 404, Work,
Services and Start a Project, and confirmed Search Console ownership through
domain-provider DNS. See the [Phase 04 report](../../reports/migration/phase-04-report.md)
for the current decisions and visual review.

## Final owner decisions (3 December 2026)

Applied by `phase06.py`: studio postcode 400394, the Google Fonts privacy
paragraph and baby-blue About section labels. The Pause / Play buttons were later
removed by owner decision: videos autoplay in loops. The header design was left unchanged by owner
decision. See `reports/migration/final-implementation-report.md`.

On phones: the header is drawn in its final form on first paint, the About opening text
uses the statement size, and the contact card is centred over a 70% black veil with a close button.
