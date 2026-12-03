# MOND 2.0 migration build

    python3 scripts/migration/build_v2.py "<MOND 2.0 folder>"     # always development (noindex)
    python3 scripts/check-migration.py [--production | --rebuild "<MOND 2.0 folder>"]
    python3 scripts/migration/set_indexing.py production           # approved launch commit only
    python3 scripts/release_gate.py --ref <release commit>         # mandatory before deployment

Never hand-edit generated files (pages, 404.html, assets/site/, sitemap.production.xml):
the next build overwrites them and the checks report the difference.

| Generated component | Source of truth |
|---|---|
| Page markup, copy, titles, descriptions | `<MOND 2.0>/v2/` |
| Megamontaj, Visual Identity page, 404 wording | pinned production commit (`publication.json` baseline), layout in `new_pages.py` |
| CSS, JS, media under `assets/site/` | `v2/` and its external dependencies (`dependency-map.json`) |
| Static Work links | `assets/js/work-taxonomy.js` + `v2-pages.js`, via `prerender_work.js` |
| Open Graph, Twitter, JSON-LD | `seo.py`, facts and attribution in `seo.json`, text read from the pages |
| Share images | sources listed in `seo.json`; record in `share-images.json` (Pillow needed only when a source changes) |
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
