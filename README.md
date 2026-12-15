# martianacademy.github.io

Root website of [**Martian Academy**](https://martianacademy.github.io): free, visual, from-zero lessons on the math behind AI.
The homepage is the front door of [Martian Academy Learn](https://martianacademy.github.io/learn/) (separate repo
[`martianacademy/learn`](https://github.com/martianacademy/learn)): school arithmetic → linear algebra → calculus →
probability → machine learning → how LLMs work, in short interactive lessons that run in the browser.

## How the site is built

GitHub Actions (`.github/workflows/pages.yml`) runs `python3 scripts/build_site.py` (zero external dependencies) and
deploys the repo root. The build writes:

- `/index.html` — the learning homepage. Track cards come from `data/learn_tracks.json`.
- `/sitemap.xml` (homepage only), `/robots.txt` (lists this sitemap **and** `/learn/sitemap.xml`), `/feed.xml`, `.nojekyll`.
- `/articles/<slug>/index.html` and `/articles/index.html` from `posts/*.md`. These older articles stay published at
  their URLs so links keep working, but they are not linked from the site or listed in the sitemap.

Run the same command locally to preview: `python3 scripts/build_site.py`, then `python3 -m http.server`.

## Updating the course cards

`data/learn_tracks.json` mirrors the tracks in the learn repo's `content/course.js` (slug, title, blurb, number of
ready lessons). When a track or lesson count changes there, update this file. Track URLs are `/learn/tracks/<slug>/`.

## Do not remove

- The Google Search Console `google-site-verification` meta tag in `scripts/build_site.py` (the property is verified with it).
- The two `Sitemap:` lines in `robots.txt` (written by `scripts/seo_feeds.py`).
