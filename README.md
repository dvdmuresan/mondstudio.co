# MOND Studio

Static website for https://www.mondstudio.co, hosted on GitHub Pages from `main`.
The site is generated from `_source/` by Python scripts (no package installation). Edit the source, never the generated pages; the workflow, commands, source-of-truth map and release boundaries are in `AGENTS.md`. The build needs neither Git history nor network.

## Structure

| Location | Purpose |
| --- | --- |
| `index.html` | Homepage |
| `<page>/index.html` | Public pages and project galleries |
| `<page>/*.css`, `<page>/*.js` | Resources used only by that page |
| `assets/css/` | Shared styles |
| `assets/js/` | Shared behavior, media playback, consent and analytics |
| `assets/fonts/` | Fonts actually used by the site, with their licenses |
| `assets/icons/` | Logos, favicon and footer marks |
| `assets/images/` | Team photos, studio image, video posters and placeholders |
| `media/videos/` | Local videos still used by the pages, grouped by project |
| `data/media-library.json` | Sanity image/video inventory: URLs, dimensions and checksums |
| `scripts/` | Local validation and IndexNow deployment notification |
| `.github/workflows/` | Existing post-deployment notification workflow |

Root `*.html` redirect pages are intentional: they preserve older public links.
`CNAME`, `robots.txt`, `sitemap.xml`, `BingSiteAuth.xml` and the IndexNow key file
must remain at the root for hosting and search discovery.

## Media

Project image originals and the Full HD hero are stored in Sanity project
`sij01e0v`, dataset `production`. Pages use responsive CDN variants; the uploaded
originals remain available in Sanity. The inventory's `original_source_paths`
are historical provenance, not local dependencies.

Local video files remain where the site still needs them. Shared local URLs
start with `/assets/` or `/media/` so they work on nested routes and the 404 page.
Keep source exports, screenshots, old optimization manifests and test output out
of the published folder. Do not put Sanity tokens or other credentials here.

## New project images

Place original images in `incoming/<project-slug>/` (for example,
`incoming/megamontaj/`). This local intake folder is ignored by Git and is not
published. Upload the originals to Sanity, record their URLs and checksums in
`data/media-library.json`, then connect the project page to responsive CDN URLs.
Archive the local originals outside the site after verifying the upload.

## Build environment

Build tools need Python 3.12, Node 22 and the pinned packages in `requirements-build.txt`
(`Pillow==12.3.0`). On macOS use a virtual environment outside the repository and install
nothing globally:

```sh
python3 -m venv ~/.venvs/mondstudio-build
source ~/.venvs/mondstudio-build/bin/activate
python -m pip install -r requirements-build.txt
```

## Check and preview

```sh
python3 scripts/check-site.py
python3 scripts/check-seo.py
python3 -m http.server 8001 --bind 127.0.0.1
```

Open http://127.0.0.1:8001/. The standard preview server is suitable for page and
image checks; it does not emulate production's HTTP byte-range video delivery.
For video behavior, also check the production CDN and a physical mobile device.
The validator checks local page/asset references, image source sets, CSS URLs,
module imports and inline JSON data without making network requests.
The SEO validator checks canonical URLs, Open Graph URLs, sitemap membership,
legacy redirect destinations and the intentional unpublished-project exclusions.

## URL consolidation

Preferred page URLs use `https://www.mondstudio.co/<page>/`; the homepage uses `/`.
Keep legacy root HTML files as instant meta-refresh redirects with matching
canonical tags, JavaScript replacement and fallback links. Do not add `noindex`
to these redirect files as a consolidation mechanism. The destination pages for
`walk-with-me`, `olivo-bistro` and `macn` must retain `noindex` and stay outside
the sitemap until explicitly approved for publication.

GitHub Pages handles HTTPS, hostname and some directory-slash HTTP redirects.
The current static hosting setup has no repository-level custom HTTP redirect
rules. Legacy HTML and explicit `index.html` aliases still return HTTP 200;
their client-side redirects must not be described as HTTP 301s. Where a legacy
`<page>.html` exists, Pages also serves it at `/<page>` before directory routing.

## Languages

English remains at the original URLs; Romanian pages live under `/ro/`.
The footer's EN / RO links switch between equivalent pages. Neither language
redirects based on browser settings or search origin. Published pairs have
self-canonical URLs, reciprocal `hreflang` links and sitemap entries.

After changing English page content, update the matching entries in
`data/ro.json`, then run `python3 scripts/build-site.py --write`. This regenerates the
Romanian HTML and its UI strings. Keep form field names and values unchanged.
Protected unpublished projects do not get Romanian copies.

Run `python3 scripts/release_gate.py --dir "$PWD"` after building; it includes
the language-pair, sitemap and form-contract checks.

## Publish

GitHub Pages publishes changes pushed to `main`. Run the validator and desktop /
mobile browser checks first. The existing workflow notifies IndexNow only after
the matching Pages deployment succeeds; it can be checked without submitting:

```sh
python3 scripts/indexnow.py --all --dry-run
```

## Cleanup recovery

The pre-cleanup files, originals and old reports were backed up outside the repository
(local, not published). Git history was not rewritten.
