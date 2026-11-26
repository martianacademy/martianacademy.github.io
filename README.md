# martianacademy.github.io

Official static website & engineering journal for [**Martian Academy**](https://martianacademy.github.io) — showcasing open-source AI agent infrastructure (`Olympus Coder`, `oly CLI`), low-VRAM streaming engines (`PhobosStream`, `DeimosStream`, `ComfyUI-PhobosStream`), and problem-and-solution systems engineering articles.

## Publishing a New Article (30 Seconds)

1. Add a new Markdown file inside `posts/YYYY-MM-DD-your-slug.md`:
   ```markdown
   ---
   title: "Your Problem & Solution Engineering Title"
   slug: "your-slug"
   date: "2026-11-28"
   author: "Suru · Martian Academy"
   summary: "140–160 character technical summary used for meta description, OpenGraph, and RSS."
   tags: ["CUDA", "PyTorch", "Systems"]
   ---

   Your Markdown content, tables, and code blocks here...
   ```
2. Push to `main` (or create the file directly in GitHub's web editor!).
   GitHub Actions automatically runs `python3 scripts/build_site.py` (zero external dependencies) to pre-render:
   - `/articles/<slug>/index.html` (with Schema.org `TechArticle` + `BreadcrumbList` JSON-LD & OpenGraph tags)
   - `/index.html` & `/articles/index.html`
   - `/sitemap.xml`, `/robots.txt`, and `/feed.xml` (RSS 2.0)

## Adding or Updating a Project

Edit `data/projects.json` and push to `main` (or run `python3 scripts/build_site.py` locally to preview).
