"""Static HTML5 & Technical SEO builder for https://martianacademy.github.io.

Renders a minimal modern dark systems-lab UI (#09090B canvas + 1px #EE6A3E hairline
accents) with full pre-rendered semantic HTML5, Schema.org JSON-LD, `sitemap.xml`,
`robots.txt`, and `feed.xml` (zero external dependencies).
"""

from __future__ import annotations

from datetime import datetime, timezone
import html
import json
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT_DIR = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from md_parser import estimate_reading_minutes, markdown_to_html, parse_frontmatter  # noqa: E402
from seo_feeds import write_seo_feeds  # noqa: E402

SITE_URL = "https://martianacademy.github.io"
SITE_NAME = "Martian Academy"
TWITTER_HANDLE = "@AcademyMartian"
DEFAULT_OG_IMAGE = f"{SITE_URL}/assets/og-cover.png"

UI_SCRIPT = """<script>
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.filter-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const g = btn.dataset.filter;
      document.querySelectorAll('.p-card').forEach(card => {
        card.classList.toggle('hidden', g !== 'all' && card.dataset.group !== g);
      });
    });
  });
  document.querySelectorAll('.cmd-copy').forEach(btn => {
    btn.addEventListener('click', () => {
      navigator.clipboard.writeText(btn.dataset.cmd || '');
      const old = btn.textContent;
      btn.textContent = 'Copied';
      setTimeout(() => { btn.textContent = old; }, 1400);
    });
  });
  const bar = document.querySelector('.progress-bar');
  if (bar) {
    window.addEventListener('scroll', () => {
      const h = document.documentElement.scrollHeight - window.innerHeight;
      bar.style.width = h > 0 ? Math.min(100, (window.scrollY / h) * 100) + '%' : '0%';
    }, { passive: true });
  }
});
</script>"""


def _extract_toc(body_html: str) -> List[Tuple[str, str]]:
    items: List[Tuple[str, str]] = []
    for m in re.finditer(r'<h2 id="([^"]+)">(.*?)</h2>', body_html):
        clean_lbl = html.unescape(re.sub(r"<[^>]+>", "", m.group(2)))
        items.append((m.group(1), clean_lbl))
    return items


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
    with_progress: bool = False,
) -> str:
    canonical_url = f"{SITE_URL}{canonical_path}"
    esc_title = html.escape(title, quote=True)
    esc_desc = html.escape(description, quote=True)
    ld_script = json.dumps(json_ld, ensure_ascii=False, indent=2)
    pub_meta = f'\n  <meta property="article:published_time" content="{published_iso}" />' if published_iso else ""
    home_curr = ' aria-current="page"' if active_nav == "home" else ""
    art_curr = ' aria-current="page"' if active_nav == "articles" else ""
    prog_div = '<div class="progress-bar" aria-hidden="true"></div>' if with_progress else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="google-site-verification" content="WzQN9lkiTKx4QrJGp1op-ZnG_VdEc24eI27Do-H2QCE" />
  <title>{esc_title}</title>
  <meta name="description" content="{esc_desc}" />
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1" />
  <meta name="theme-color" content="#09090b" />
  <link rel="canonical" href="{canonical_url}" />
  <link rel="icon" type="image/png" sizes="96x96" href="/assets/favicon-96.png" />
  <link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png" />
  <link rel="apple-touch-icon" href="/assets/apple-touch-icon.png" />
  <link rel="alternate" type="application/rss+xml" title="{SITE_NAME} Engineering RSS" href="{SITE_URL}/feed.xml" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet" />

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
  {prog_div}
  <div class="bg-grid" aria-hidden="true"></div>
  <header class="site-header">
    <div class="container nav-inner">
      <a class="brand-link" href="/">
        <img class="brand-mark" src="/assets/logo-64.png" alt="Martian Academy logo" width="28" height="28" />
        <span>Martian Academy</span>
        <span class="brand-tag">LABS</span>
      </a>
      <nav class="nav-links" aria-label="Primary">
        <a href="/#projects"{home_curr}>Systems</a>
        <a href="/learn/" title="Free interactive lessons: linear algebra, machine learning and how LLMs work">Learn</a>
        <a href="/articles/"{art_curr}>Engineering Journal</a>
        <a href="/feed.xml">RSS</a>
        <a href="https://x.com/AcademyMartian" rel="noopener">X</a>
        <a class="nav-gh" href="https://github.com/martianacademy" rel="noopener">@martianacademy ↗</a>
      </nav>
    </div>
  </header>

  <main>
{body_html}
  </main>

  <footer class="site-footer">
    <div class="container footer-inner">
      <span>© {datetime.now(timezone.utc).year} Martian Academy · Autonomous AI Agent &amp; Low-VRAM Inference Lab</span>
      <div class="footer-links">
        <a href="https://github.com/martianacademy" rel="noopener">GitHub</a>
        <a href="https://x.com/AcademyMartian" rel="noopener">@AcademyMartian</a>
        <a href="/articles/">Articles</a>
        <a href="/sitemap.xml">Sitemap</a>
        <a href="/feed.xml">RSS</a>
      </div>
    </div>
  </footer>
  {UI_SCRIPT}
</body>
</html>
"""


def _render_project_card(p: Dict[str, Any], idx_code: str = "") -> str:
    group = html.escape(str(p.get("group") or "tooling"), quote=True)
    icon_html = (
        f'<img class="p-icon" src="{html.escape(p["icon"], quote=True)}" alt="{html.escape(p["name"], quote=True)} icon" loading="lazy" />'
        if p.get("icon")
        else f'<div class="p-glyph" aria-hidden="true">{html.escape(idx_code or p["name"][:2].upper())}</div>'
    )
    cmd = str(p.get("install_cmd") or "").strip()
    cmd_html = (
        f'<div class="cmd-box"><span>$ {html.escape(cmd)}</span>'
        f'<button type="button" class="cmd-copy" data-cmd="{html.escape(cmd, quote=True)}">Copy</button></div>'
        if cmd
        else ""
    )
    metrics_html = "".join(f'<span class="chip chip-outline">{html.escape(m)}</span>' for m in p.get("metrics", []))
    stack_str = " · ".join(html.escape(s) for s in p.get("stack", [])[:4])
    live_link = (
        f'<a href="{html.escape(p["live_url"], quote=True)}" rel="noopener">{html.escape(p["live_label"] or "Live")} ↗</a>'
        if p.get("live_url")
        else ""
    )
    return f"""
      <article class="p-card" data-group="{group}">
        <div>
          <div class="p-head">
            <div class="p-id">
              {icon_html}
              <div>
                <div class="p-cat">{html.escape(p["category"])}</div>
                <h3 class="p-name"><a href="{html.escape(p["github_url"], quote=True)}" rel="noopener">{html.escape(p["name"])}</a></h3>
              </div>
            </div>
            <a class="p-arrow" href="{html.escape(p["github_url"], quote=True)}" aria-label="Open {html.escape(p["name"], quote=True)} on GitHub" rel="noopener">↗</a>
          </div>
          <p class="p-tagline">{html.escape(p["tagline"])}</p>
          <p class="p-desc">{html.escape(p["description"])}</p>
          {cmd_html}
          <div class="p-metrics">{metrics_html}</div>
        </div>
        <div class="p-foot">
          <div class="p-links">
            <a href="{html.escape(p["github_url"], quote=True)}" rel="noopener">Source ↗</a>
            {live_link}
          </div>
          <span class="p-stack">{stack_str}</span>
        </div>
      </article>"""


def _render_journal_row(post: Dict[str, Any], heading_tag: str = "h3") -> str:
    chips = "".join(f'<span class="chip">{html.escape(t)}</span>' for t in post.get("tags", []))
    url = f"/articles/{post['slug']}/"
    return f"""
      <a class="journal-row" href="{url}">
        <time class="j-date" datetime="{post['date']}">{post['date']}</time>
        <div>
          <{heading_tag} class="j-title">{html.escape(post['title'])}</{heading_tag}>
          <p class="j-sum">{html.escape(post['summary'])}</p>
          <div class="p-metrics" style="margin-bottom:0">{chips}</div>
        </div>
        <span class="j-read">{post['reading_min']} min read →</span>
      </a>"""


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

    # 1. Standalone SEO Article Pages with Sticky TOC & Reading Progress Hairline
    for post in posts:
        art_dir = ROOT_DIR / "articles" / post["slug"]
        art_dir.mkdir(parents=True, exist_ok=True)
        tags_html = "".join(f'<span class="chip chip-outline">{html.escape(t)}</span>' for t in post["tags"])
        toc_links = "".join(
            f'<a href="#{html.escape(sec_id, quote=True)}">{html.escape(lbl)}</a>'
            for sec_id, lbl in _extract_toc(post["body_html"])
        )
        toc_html = (
            f'<aside class="toc-aside" aria-label="Table of contents"><div class="toc-title">On This Page</div>{toc_links}</aside>'
            if toc_links
            else '<aside class="toc-aside"></aside>'
        )
        art_body = f"""
    <div class="article-layout">
      <article itemscope itemtype="https://schema.org/TechArticle">
        <nav class="breadcrumb" aria-label="Breadcrumb">
          <a href="/">Home</a> &nbsp;/&nbsp; <a href="/articles/">Journal</a> &nbsp;/&nbsp; <span>{html.escape(post['date'])}</span>
        </nav>
        <header class="article-header">
          <div class="j-date">
            <time datetime="{post['date']}" itemprop="datePublished">{post['date']}</time> · {post['reading_min']} min read · <span itemprop="author">{html.escape(post['author'])}</span>
          </div>
          <h1 itemprop="headline">{html.escape(post['title'])}</h1>
          <p class="hero-lead" style="margin-bottom:18px" itemprop="description">{html.escape(post['summary'])}</p>
          <div class="p-metrics">{tags_html}</div>
        </header>
        <div class="article-body" itemprop="articleBody">
{post['body_html']}
        </div>
      </article>
      {toc_html}
    </div>"""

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
                    "logo": {"@type": "ImageObject", "url": f"{SITE_URL}/assets/logo-512.png", "width": 512, "height": 512},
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
                    {"@type": "ListItem", "position": 2, "name": "Engineering Journal", "item": f"{SITE_URL}/articles/"},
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
                with_progress=True,
            ),
            encoding="utf-8",
        )

    # 2. /articles/index.html Engineering Journal Ledger
    articles_dir = ROOT_DIR / "articles"
    articles_dir.mkdir(parents=True, exist_ok=True)
    archive_rows = "".join(_render_journal_row(p, heading_tag="h2") for p in posts)
    archive_body = f"""
    <section class="hero">
      <div class="container">
        <div class="status-pill"><span class="status-dot"></span><span>SYSTEMS ENGINEERING JOURNAL</span></div>
        <h1>Problem &amp; Solution Writeups.</h1>
        <p class="hero-lead">Root-cause GPU allocator investigations, CUDA Triton &amp; Apple Metal kernel benchmarks, negative experimental results, and reproducible low-VRAM architectures.</p>
      </div>
    </section>
    <section class="section">
      <div class="container">
        <div class="journal-ledger">{archive_rows}</div>
      </div>
    </section>"""
    (articles_dir / "index.html").write_text(
        _page_shell(
            title=f"Engineering Journal — {SITE_NAME}",
            description="Systems engineering problem-and-solution writeups on Zero-VRAM Diffusion Transformers, Sparse MoE LLMs, CUDA Triton, and Apple Silicon MLX.",
            canonical_path="/articles/",
            og_type="website",
            json_ld={"@context": "https://schema.org", "@type": "Blog", "name": f"{SITE_NAME} Engineering Journal", "url": f"{SITE_URL}/articles/"},
            body_html=archive_body,
            active_nav="articles",
        ),
        encoding="utf-8",
    )

    # 3. /index.html Modern Minimal Dark Homepage
    featured = [p for p in projects if p.get("featured")]
    secondary = [p for p in projects if not p.get("featured")]
    bento_html = "".join(_render_project_card(p) for p in featured)
    tools_html = "".join(_render_project_card(p, idx_code=f"0{i+1}") for i, p in enumerate(secondary))
    home_journal = "".join(_render_journal_row(p, heading_tag="h3") for p in posts)

    home_body = f"""
    <section class="hero">
      <div class="container">
        <div class="status-pill">
          <span class="status-dot"></span>
          <span>PhobosStream v0.5.0 &amp; DeimosStream v0.5.0 — Live on PyPI &amp; Comfy Registry</span>
        </div>
        <h1>Systems infrastructure for autonomous agents &amp; memory-bounded AI.</h1>
        <p class="hero-lead">Martian Academy builds open-source multi-agent coding workbenches and low-VRAM streaming engines across NVIDIA CUDA, Triton, C++17, and Apple Silicon Metal — engineered to run 14B–35B+ models on consumer hardware without sacrificing precision.</p>
        <div class="hero-actions">
          <a class="btn btn-outline-accent" href="#projects">Explore Open-Source Systems ↓</a>
          <a class="btn" href="/articles/">Read Engineering Journal →</a>
          <a class="btn" href="https://github.com/martianacademy" rel="noopener">GitHub (@martianacademy) ↗</a>
        </div>
      </div>
    </section>

    <div class="container">
      <div class="stats-strip" aria-label="Verified hardware telemetry">
        <div class="stat-cell">
          <div class="stat-val">1.76 GiB</div>
          <div class="stat-lbl">Peak VRAM running 25.6 GB BF16 HunyuanVideo-13B</div>
        </div>
        <div class="stat-cell">
          <div class="stat-val">3.77 GiB</div>
          <div class="stat-lbl">Peak VRAM streaming 35B Qwen3.6 MoE (10,240 experts)</div>
        </div>
        <div class="stat-cell">
          <div class="stat-val">40.85×</div>
          <div class="stat-lbl">Fused CUDA Triton Q4 GEMV speedup over PyTorch</div>
        </div>
        <div class="stat-cell">
          <div class="stat-val">100% MIT</div>
          <div class="stat-lbl">Open-source engines, ComfyUI nodes &amp; ACP tooling</div>
        </div>
      </div>
    </div>

    <section class="section" id="projects">
      <div class="container">
        <div class="section-head">
          <div>
            <div class="section-kicker">Open-Source Architecture</div>
            <h2 class="section-title">Core Engines &amp; Workbenches</h2>
            <p class="section-sub">Flagship streaming runtimes, multi-agent IDEs, and developer SDKs.</p>
          </div>
          <div class="filter-bar" role="tablist" aria-label="Filter projects">
            <button type="button" class="filter-btn active" data-filter="all">All ({len(projects)})</button>
            <button type="button" class="filter-btn" data-filter="inference">Inference Engines</button>
            <button type="button" class="filter-btn" data-filter="agents">Agent Infra</button>
            <button type="button" class="filter-btn" data-filter="tooling">Tooling &amp; SDKs</button>
          </div>
        </div>
        <div class="bento-grid">{bento_html}</div>
        <div class="tool-grid">{tools_html}</div>
      </div>
    </section>

    <section class="section" id="articles">
      <div class="container">
        <div class="section-head">
          <div>
            <div class="section-kicker">Engineering Notes</div>
            <h2 class="section-title">Problem &amp; Solution Deep-Dives</h2>
            <p class="section-sub">Measured hardware benchmarks, subtle PyTorch &amp; CUDA bugs, and architectural trade-offs.</p>
          </div>
          <a class="btn" href="/articles/">All Articles &amp; RSS →</a>
        </div>
        <div class="journal-ledger">{home_journal}</div>
      </div>
    </section>"""

    home_ld = [
        {
            "@context": "https://schema.org",
            "@type": "Organization",
            "name": SITE_NAME,
            "url": SITE_URL,
            "logo": f"{SITE_URL}/assets/logo-512.png",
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

    # 4. Sitemap, Robots.txt, RSS 2.0 Feed, .nojekyll
    write_seo_feeds(ROOT_DIR, SITE_URL, SITE_NAME, posts)
    print(f"Built {len(projects)} projects and {len(posts)} articles -> {ROOT_DIR}")


if __name__ == "__main__":
    build_all()
