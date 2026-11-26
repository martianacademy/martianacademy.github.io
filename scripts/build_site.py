"""Static HTML5 & Technical SEO builder for https://martianacademy.github.io.

Generates pre-rendered semantic HTML pages (`index.html`, `articles/index.html`,
`articles/<slug>/index.html`), Schema.org JSON-LD (`Organization`, `ItemList`,
`Blog`, `TechArticle`, `BreadcrumbList`), `sitemap.xml`, `robots.txt`, `feed.xml`,
and `.nojekyll` using only the Python standard library.
"""

from __future__ import annotations

from datetime import datetime, timezone
import html
import json
from pathlib import Path
import sys
from typing import Any, Dict, List

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT_DIR = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from md_parser import estimate_reading_minutes, markdown_to_html, parse_frontmatter  # noqa: E402

SITE_URL = "https://martianacademy.github.io"
SITE_NAME = "Martian Academy"
TWITTER_HANDLE = "@AcademyMartian"
DEFAULT_OG_IMAGE = f"{SITE_URL}/assets/og-cover.png"


def _page_shell(
    *,
    title: str,
    description: str,
    canonical_path: str,
    og_type: str,
    json_ld: Any,
    body_html: str,
    active_nav: str = "home",
    published_iso: str = "",
) -> str:
    canonical_url = f"{SITE_URL}{canonical_path}"
    esc_title = html.escape(title, quote=True)
    esc_desc = html.escape(description, quote=True)
    ld_script = json.dumps(json_ld, ensure_ascii=False, indent=2)
    pub_meta = (
        f'\n  <meta property="article:published_time" content="{published_iso}" />'
        if published_iso
        else ""
    )
    home_curr = ' aria-current="page"' if active_nav == "home" else ""
    art_curr = ' aria-current="page"' if active_nav == "articles" else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc_title}</title>
  <meta name="description" content="{esc_desc}" />
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1" />
  <meta name="theme-color" content="#181110" />
  <link rel="canonical" href="{canonical_url}" />
  <link rel="icon" type="image/svg+xml" href="/assets/favicon.svg" />
  <link rel="alternate" type="application/rss+xml" title="{SITE_NAME} Engineering RSS" href="{SITE_URL}/feed.xml" />

  <meta property="og:site_name" content="{SITE_NAME}" />
  <meta property="og:title" content="{esc_title}" />
  <meta property="og:description" content="{esc_desc}" />
  <meta property="og:type" content="{og_type}" />
  <meta property="og:url" content="{canonical_url}" />
  <meta property="og:image" content="{DEFAULT_OG_IMAGE}" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />{pub_meta}

  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:site" content="{TWITTER_HANDLE}" />
  <meta name="twitter:creator" content="{TWITTER_HANDLE}" />
  <meta name="twitter:title" content="{esc_title}" />
  <meta name="twitter:description" content="{esc_desc}" />
  <meta name="twitter:image" content="{DEFAULT_OG_IMAGE}" />

  <link rel="stylesheet" href="/assets/styles.css" />
  <script type="application/ld+json">
{ld_script}
  </script>
</head>
<body>
  <header class="site-header">
    <div class="container nav-inner">
      <a class="brand-link" href="/">
        <img src="/assets/favicon.svg" alt="Martian Academy geometric emblem" width="32" height="32" />
        <span>Martian Academy</span>
      </a>
      <nav class="nav-links" aria-label="Primary">
        <a href="/#projects"{home_curr}>Projects</a>
        <a href="/articles/"{art_curr}>Engineering Articles</a>
        <a href="/feed.xml">RSS</a>
        <a href="https://github.com/martianacademy" rel="noopener">GitHub</a>
        <a href="https://x.com/AcademyMartian" rel="noopener">X</a>
      </nav>
    </div>
  </header>

  <main>
{body_html}
  </main>

  <footer class="site-footer">
    <div class="container footer-inner">
      <span>© {datetime.now(timezone.utc).year} Martian Academy · Open-Source AI Agent &amp; Low-VRAM Systems Engineering</span>
      <span>
        <a href="https://github.com/martianacademy" rel="noopener">GitHub</a> ·
        <a href="https://x.com/AcademyMartian" rel="noopener">@AcademyMartian</a> ·
        <a href="/sitemap.xml">Sitemap</a> ·
        <a href="/feed.xml">RSS Feed</a>
      </span>
    </div>
  </footer>
</body>
</html>
"""


def _render_project_card(p: Dict[str, Any]) -> str:
    icon_html = (
        f'<img class="project-icon" src="{html.escape(p["icon"], quote=True)}" alt="{html.escape(p["name"], quote=True)} icon" loading="lazy" />'
        if p.get("icon")
        else f'<div class="project-glyph" aria-hidden="true">{html.escape(p["name"][:2].upper())}</div>'
    )
    metrics_html = "".join(
        f'<span class="pill pill-accent">{html.escape(m)}</span>' for m in p.get("metrics", [])
    )
    stack_html = "".join(f'<span class="pill">{html.escape(s)}</span>' for s in p.get("stack", []))
    live_link = (
        f'<a href="{html.escape(p["live_url"], quote=True)}" rel="noopener">{html.escape(p["live_label"] or "Live")} →</a>'
        if p.get("live_url")
        else ""
    )
    return f"""
      <article class="project-card">
        <div>
          <div class="project-top">
            {icon_html}
            <div>
              <div class="project-cat">{html.escape(p["category"])}</div>
              <h3 class="project-name"><a href="{html.escape(p["github_url"], quote=True)}" rel="noopener">{html.escape(p["name"])}</a></h3>
            </div>
          </div>
          <p class="project-tagline">{html.escape(p["tagline"])}</p>
          <p class="project-desc">{html.escape(p["description"])}</p>
          <div class="metric-pills">{metrics_html}</div>
          <div class="tag-list">{stack_html}</div>
        </div>
        <div class="card-links">
          <a href="{html.escape(p["github_url"], quote=True)}" rel="noopener">GitHub Repository →</a>
          {live_link}
        </div>
      </article>"""


def _render_article_card(post: Dict[str, Any], heading_tag: str = "h3") -> str:
    tags_html = "".join(f'<span class="pill">{html.escape(t)}</span>' for t in post.get("tags", []))
    url = f"/articles/{post['slug']}/"
    return f"""
      <article class="article-card">
        <div class="article-meta">
          <time datetime="{post['date']}">{post['date']}</time>
          <span>·</span>
          <span>{post['reading_min']} min read</span>
        </div>
        <{heading_tag}><a href="{url}">{html.escape(post['title'])}</a></{heading_tag}>
        <p class="article-summary">{html.escape(post['summary'])}</p>
        <div class="tag-list">{tags_html}</div>
        <a href="{url}"><strong>Read full problem &amp; solution breakdown →</strong></a>
      </article>"""


def load_posts() -> List[Dict[str, Any]]:
    posts: List[Dict[str, Any]] = []
    for md_file in sorted((ROOT_DIR / "posts").glob("*.md"), reverse=True):
        raw = md_file.read_text(encoding="utf-8")
        meta, body_md = parse_frontmatter(raw)
        slug = str(meta.get("slug") or md_file.stem)
        posts.append(
            {
                "title": str(meta.get("title") or slug),
                "slug": slug,
                "date": str(meta.get("date") or "2026-11-27"),
                "author": str(meta.get("author") or "Suru · Martian Academy"),
                "summary": str(meta.get("summary") or ""),
                "tags": list(meta.get("tags") or []),
                "reading_min": estimate_reading_minutes(body_md),
                "body_html": markdown_to_html(body_md),
            }
        )
    posts.sort(key=lambda x: x["date"], reverse=True)
    return posts


def build_all() -> None:
    projects: List[Dict[str, Any]] = json.loads((ROOT_DIR / "data" / "projects.json").read_text(encoding="utf-8"))
    posts = load_posts()

    # 1. Build standalone SEO page for each article
    for post in posts:
        art_dir = ROOT_DIR / "articles" / post["slug"]
        art_dir.mkdir(parents=True, exist_ok=True)
        tags_html = "".join(f'<span class="pill pill-accent">{html.escape(t)}</span>' for t in post["tags"])
        art_body = f"""
    <article class="article-shell" itemscope itemtype="https://schema.org/TechArticle">
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <a href="/">Home</a> / <a href="/articles/">Engineering Articles</a> / <span>{html.escape(post['slug'])}</span>
      </nav>
      <header class="article-header">
        <div class="article-meta">
          <time datetime="{post['date']}" itemprop="datePublished">{post['date']}</time>
          <span>·</span>
          <span>{post['reading_min']} min read</span>
          <span>·</span>
          <span itemprop="author">{html.escape(post['author'])}</span>
        </div>
        <h1 itemprop="headline">{html.escape(post['title'])}</h1>
        <p class="hero-lead" itemprop="description">{html.escape(post['summary'])}</p>
        <div class="tag-list">{tags_html}</div>
      </header>
      <div class="article-body" itemprop="articleBody">
{post['body_html']}
      </div>
    </article>"""

        art_ld = [
            {
                "@context": "https://schema.org",
                "@type": "TechArticle",
                "headline": post["title"],
                "description": post["summary"],
                "datePublished": post["date"],
                "dateModified": post["date"],
                "author": {"@type": "Person", "name": post["author"], "url": "https://github.com/martianacademy"},
                "publisher": {
                    "@type": "Organization",
                    "name": SITE_NAME,
                    "url": SITE_URL,
                    "logo": {"@type": "ImageObject", "url": f"{SITE_URL}/assets/favicon.svg"},
                },
                "mainEntityOfPage": f"{SITE_URL}/articles/{post['slug']}/",
                "image": DEFAULT_OG_IMAGE,
                "keywords": ", ".join(post["tags"]),
            },
            {
                "@context": "https://schema.org",
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE_URL}/"},
                    {"@type": "ListItem", "position": 2, "name": "Articles", "item": f"{SITE_URL}/articles/"},
                    {"@type": "ListItem", "position": 3, "name": post["title"], "item": f"{SITE_URL}/articles/{post['slug']}/"},
                ],
            },
        ]
        (art_dir / "index.html").write_text(
            _page_shell(
                title=f"{post['title']} — {SITE_NAME}",
                description=post["summary"],
                canonical_path=f"/articles/{post['slug']}/",
                og_type="article",
                json_ld=art_ld,
                body_html=art_body,
                active_nav="articles",
                published_iso=f"{post['date']}T00:00:00Z",
            ),
            encoding="utf-8",
        )

    # 2. Build /articles/index.html archive
    articles_dir = ROOT_DIR / "articles"
    articles_dir.mkdir(parents=True, exist_ok=True)
    archive_cards = "".join(_render_article_card(p, heading_tag="h2") for p in posts)
    archive_body = f"""
    <section class="hero">
      <div class="container">
        <span class="eyebrow">Systems Engineering Notes</span>
        <h1>Problem &amp; Solution Deep-Dives</h1>
        <p class="hero-lead">Empirical hardware benchmarks, GPU memory allocator investigations, CUDA Triton &amp; Apple Metal kernels, and zero-VRAM inference architectures — zero marketing fluff.</p>
      </div>
    </section>
    <section class="section">
      <div class="container">
        <div class="article-list">{archive_cards}</div>
      </div>
    </section>"""
    archive_ld = {
        "@context": "https://schema.org",
        "@type": "Blog",
        "name": f"{SITE_NAME} Engineering Articles",
        "url": f"{SITE_URL}/articles/",
        "description": "Deep-dive systems engineering writeups on CUDA, Apple MLX, Sparse MoE paging, and Zero-VRAM Diffusion Transformers.",
    }
    (articles_dir / "index.html").write_text(
        _page_shell(
            title=f"Engineering Articles — {SITE_NAME}",
            description="Systems engineering problem-and-solution articles on Zero-VRAM Diffusion Transformers, Sparse MoE LLMs, CUDA Triton, and Apple Silicon MLX.",
            canonical_path="/articles/",
            og_type="website",
            json_ld=archive_ld,
            body_html=archive_body,
            active_nav="articles",
        ),
        encoding="utf-8",
    )

    # 3. Build /index.html homepage
    proj_cards = "".join(_render_project_card(p) for p in projects)
    home_articles = "".join(_render_article_card(p, heading_tag="h3") for p in posts)
    home_body = f"""
    <section class="hero">
      <div class="container">
        <span class="eyebrow">Open-Source AI Systems Lab</span>
        <h1>Autonomous Agent Infrastructure &amp; Low-VRAM Local Inference.</h1>
        <p class="hero-lead">We build high-efficiency systems software for multi-agent coding workbenches and memory-bounded LLM &amp; Diffusion execution across NVIDIA CUDA, Triton, C++17, and Apple Silicon Metal (MLX).</p>
        <div class="hero-actions">
          <a class="btn btn-primary" href="#projects">Explore Open-Source Projects</a>
          <a class="btn" href="/articles/">Read Engineering Articles</a>
          <a class="btn" href="https://github.com/martianacademy" rel="noopener">GitHub (@martianacademy)</a>
        </div>
      </div>
    </section>

    <section class="section" id="projects">
      <div class="container">
        <div class="section-header">
          <div>
            <h2 class="section-title">Open-Source Systems &amp; Developer Tools</h2>
            <p class="section-sub">Production engines, ComfyUI nodes, ACP coding agents, and developer SDKs shipped under open licenses.</p>
          </div>
        </div>
        <div class="project-grid">{proj_cards}</div>
      </div>
    </section>

    <section class="section" id="articles">
      <div class="container">
        <div class="section-header">
          <div>
            <h2 class="section-title">Latest Engineering Articles</h2>
            <p class="section-sub">Problem statements, root-cause debugging notes, negative benchmark results, and verified hardware measurements.</p>
          </div>
          <a href="/articles/">View all articles &amp; RSS →</a>
        </div>
        <div class="article-list">{home_articles}</div>
      </div>
    </section>"""

    home_ld = [
        {
            "@context": "https://schema.org",
            "@type": "Organization",
            "name": SITE_NAME,
            "url": SITE_URL,
            "logo": f"{SITE_URL}/assets/favicon.svg",
            "sameAs": [
                "https://github.com/martianacademy",
                "https://x.com/AcademyMartian",
                "https://pypi.org/project/phobos-stream/",
                "https://pypi.org/project/deimos-stream/",
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "ItemList",
            "name": "Martian Academy Open-Source Projects",
            "itemListElement": [
                {
                    "@type": "SoftwareSourceCode",
                    "position": idx + 1,
                    "name": p["name"],
                    "description": p["description"],
                    "codeRepository": p["github_url"],
                    "url": p["live_url"] or p["github_url"],
                }
                for idx, p in enumerate(projects)
            ],
        },
    ]
    (ROOT_DIR / "index.html").write_text(
        _page_shell(
            title="Martian Academy — Autonomous AI Agents & Zero-VRAM Inference Systems",
            description="Open-source AI systems engineering lab building Olympus Coder, PhobosStream (Zero-VRAM Diffusion), DeimosStream (Sparse MoE Paging), and developer tools.",
            canonical_path="/",
            og_type="website",
            json_ld=home_ld,
            body_html=home_body,
            active_nav="home",
        ),
        encoding="utf-8",
    )

    # 4. Sitemap, Robots.txt, RSS 2.0 Feed, and .nojekyll
    today = posts[0]["date"] if posts else datetime.now(timezone.utc).strftime("%Y-%m-%d")
    urls = [
        (f"{SITE_URL}/", today, "1.0"),
        (f"{SITE_URL}/articles/", today, "0.9"),
    ] + [(f"{SITE_URL}/articles/{p['slug']}/", p["date"], "0.8") for p in posts]

    sitemap_items = "\n".join(
        f"  <url>\n    <loc>{loc}</loc>\n    <lastmod>{mod}</lastmod>\n    <priority>{prio}</priority>\n  </url>"
        for loc, mod, prio in urls
    )
    (ROOT_DIR / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_items}\n</urlset>\n',
        encoding="utf-8",
    )
    (ROOT_DIR / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n",
        encoding="utf-8",
    )

    rss_items = []
    for p in posts:
        link = f"{SITE_URL}/articles/{p['slug']}/"
        pub_rfc = datetime.strptime(p["date"], "%Y-%m-%d").strftime("%a, %d %b %Y 00:00:00 +0000")
        rss_items.append(
            f"    <item>\n"
            f"      <title>{html.escape(p['title'])}</title>\n"
            f"      <link>{link}</link>\n"
            f"      <guid isPermaLink=\"true\">{link}</guid>\n"
            f"      <pubDate>{pub_rfc}</pubDate>\n"
            f"      <description>{html.escape(p['summary'])}</description>\n"
            f"    </item>"
        )
    (ROOT_DIR / "feed.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0">\n  <channel>\n'
        f"    <title>{SITE_NAME} Engineering Articles</title>\n"
        f"    <link>{SITE_URL}/</link>\n"
        f"    <description>Problem and solution systems engineering notes from Martian Academy.</description>\n"
        f"    <language>en-us</language>\n"
        f'{chr(10).join(rss_items)}\n  </channel>\n</rss>\n',
        encoding="utf-8",
    )
    (ROOT_DIR / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Built {len(projects)} projects and {len(posts)} articles -> {ROOT_DIR}")


if __name__ == "__main__":
    build_all()
