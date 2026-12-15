"""Static HTML5 & Technical SEO builder for https://martianacademy.github.io.

The root site is the front door of Martian Academy Learn (https://martianacademy.github.io/learn/,
repo martianacademy/learn): a learning-only homepage built from `data/learn_tracks.json`.
Minimal dark UI (#09090B canvas + 1px #EE6A3E hairline accents), pre-rendered semantic HTML5,
Schema.org JSON-LD, `sitemap.xml`, `robots.txt` and `feed.xml` (zero external dependencies).

The two older articles under /articles/<slug>/ (and the /articles/ index) are still built so their
URLs keep working, but nothing links to them and they are left out of the sitemap.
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

LEARN_URL = "/learn/"
LEARN_REPO = "https://github.com/martianacademy/learn"

UI_SCRIPT = """<script>
document.addEventListener('DOMContentLoaded', () => {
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
    published_iso: str = "",
    with_progress: bool = False,
) -> str:
    canonical_url = f"{SITE_URL}{canonical_path}"
    esc_title = html.escape(title, quote=True)
    esc_desc = html.escape(description, quote=True)
    ld_script = json.dumps(json_ld, ensure_ascii=False, indent=2)
    pub_meta = f'\n  <meta property="article:published_time" content="{published_iso}" />' if published_iso else ""
    prog_div = '<div class="progress-bar" aria-hidden="true"></div>' if with_progress else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="google-site-verification" content="CZRYW1y2_sVxzeTn7hteTwAFIAXnWtfSqV2T8RQGFF0" />
  <title>{esc_title}</title>
  <meta name="description" content="{esc_desc}" />
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1" />
  <meta name="theme-color" content="#09090b" />
  <link rel="canonical" href="{canonical_url}" />
  <link rel="icon" type="image/png" sizes="96x96" href="/assets/favicon-96.png" />
  <link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png" />
  <link rel="apple-touch-icon" href="/assets/apple-touch-icon.png" />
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
      </a>
      <nav class="nav-links" aria-label="Primary">
        <a href="{LEARN_URL}" title="Free interactive lessons: the math behind AI, from zero">Learn</a>
        <a href="{LEARN_URL}course/">Course map</a>
        <a href="{LEARN_URL}practice/">Practice</a>
        <a href="{LEARN_URL}glossary/">Glossary</a>
        <a class="nav-gh" href="{LEARN_REPO}" rel="noopener">GitHub ↗</a>
      </nav>
    </div>
  </header>

  <main>
{body_html}
  </main>

  <footer class="site-footer">
    <div class="container footer-inner">
      <span>© {datetime.now(timezone.utc).year} Martian Academy · Free, visual lessons on the math behind AI</span>
      <div class="footer-links">
        <a href="{LEARN_URL}">Learn</a>
        <a href="{LEARN_URL}course/">Course map</a>
        <a href="{LEARN_REPO}" rel="noopener">GitHub</a>
        <a href="https://x.com/AcademyMartian" rel="noopener">@AcademyMartian</a>
      </div>
    </div>
  </footer>
  {UI_SCRIPT}
</body>
</html>
"""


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
    tracks: List[Dict[str, Any]] = json.loads((ROOT_DIR / "data" / "learn_tracks.json").read_text(encoding="utf-8"))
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
          <a href="/">Home</a> &nbsp;/&nbsp; <span>{html.escape(post['date'])}</span>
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
                    {"@type": "ListItem", "position": 2, "name": post["title"], "item": f"{SITE_URL}/articles/{post['slug']}/"},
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
                published_iso=f"{post['date']}T00:00:00Z",
                with_progress=True,
            ),
            encoding="utf-8",
        )

    # 2. /articles/index.html (kept at its URL so nothing 404s; not linked from any page)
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
        ),
        encoding="utf-8",
    )

    # 3. /index.html — learning-only homepage (front door of Martian Academy Learn)
    n_lessons = sum(int(t["lessons"]) for t in tracks)
    n_tracks = len(tracks)
    track_cards = "".join(
        f"""
          <a class="t-card" href="{LEARN_URL}tracks/{html.escape(t['slug'], quote=True)}/">
            <div class="t-top">
              <span class="t-num">Track {int(t['num'])}</span>
              <span class="t-count">{int(t['lessons'])} lesson{'s' if int(t['lessons']) != 1 else ''}</span>
            </div>
            <h3 class="t-title">{html.escape(t['title'])}</h3>
            <p class="t-blurb">{html.escape(t['blurb'])}</p>
          </a>"""
        for t in tracks
    )
    learn_tools = [
        ("playground/", "Linear algebra playground", "Graph lines, drag vectors and watch a matrix transform the plane."),
        ("python-sandbox/", "Python sandbox", "Run Python with NumPy in your browser. Nothing to install."),
        ("llm-xray/", "LLM X-ray", "Follow one prompt through a real tiny transformer, step by step."),
        ("glossary/", "Glossary", "Plain-English definitions of AI terms, linked to the lessons."),
    ]
    tool_cards = "".join(
        f"""
          <a class="tool-card" href="{LEARN_URL}{path}">
            <h3 class="tool-name">{html.escape(name)}&nbsp;<span aria-hidden="true">→</span></h3>
            <p class="tool-desc">{html.escape(desc)}</p>
          </a>"""
        for path, name, desc in learn_tools
    )

    home_body = f"""
    <section class="hero">
      <div class="container">
        <div class="status-pill">
          <span class="status-dot"></span>
          <span>Free · {n_lessons} lessons · {n_tracks} tracks</span>
        </div>
        <h1>Learn the math behind AI, from zero.</h1>
        <p class="hero-lead">Martian Academy is a free, visual course. Start with school arithmetic and the number line, then work through linear algebra, calculus, probability and machine learning, and finish by looking inside a tiny language model to see how LLMs work.</p>
        <div class="hero-actions">
          <a class="btn btn-primary" href="{LEARN_URL}">Start learning →</a>
          <a class="btn" href="{LEARN_URL}preface/">Read the introduction</a>
          <a class="btn" href="{LEARN_URL}python-primer/">Python &amp; NumPy primer</a>
        </div>
      </div>
    </section>

    <div class="container">
      <div class="stats-strip" aria-label="The course at a glance">
        <div class="stat-cell">
          <div class="stat-val">{n_lessons}</div>
          <div class="stat-lbl">Short lessons, in order</div>
        </div>
        <div class="stat-cell">
          <div class="stat-val">{n_tracks}</div>
          <div class="stat-lbl">Tracks, from numbers to LLMs</div>
        </div>
        <div class="stat-cell">
          <div class="stat-val">0</div>
          <div class="stat-lbl">Installs: everything runs in the browser</div>
        </div>
        <div class="stat-cell">
          <div class="stat-val">Free</div>
          <div class="stat-lbl">No account, no sign-up</div>
        </div>
      </div>
    </div>

    <section class="section" id="tracks">
      <div class="container">
        <div class="section-head">
          <div>
            <div class="section-kicker">What you will learn</div>
            <h2 class="section-title">{n_tracks} tracks, one path</h2>
            <p class="section-sub">Each track builds on the one before. Start at Track 1, or jump to the part you need.</p>
          </div>
          <a class="btn" href="{LEARN_URL}course/">See the full course map →</a>
        </div>
        <div class="track-grid">{track_cards}
        </div>
      </div>
    </section>

    <section class="section" id="how">
      <div class="container">
        <div class="section-head">
          <div>
            <div class="section-kicker">How it works</div>
            <h2 class="section-title">See it, practise it, code it</h2>
          </div>
        </div>
        <div class="how-grid">
          <div class="how-cell">
            <h3>See every idea step by step</h3>
            <p>Interactive widgets in the lessons: move points and vectors, change a number and watch what happens.</p>
          </div>
          <div class="how-cell">
            <h3>Practise with instant feedback</h3>
            <p>Every lesson has auto-checked problems and a short quiz, with hints and worked solutions when you are stuck.</p>
          </div>
          <div class="how-cell">
            <h3>Optional Python in the browser</h3>
            <p>Live Python cells with NumPy. Python loads on your first run; you never install anything.</p>
          </div>
          <div class="how-cell">
            <h3>Free, no sign-up</h3>
            <p>No account needed. Your progress is saved in your own browser, on your device.</p>
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="tools">
      <div class="container">
        <div class="section-head">
          <div>
            <div class="section-kicker">Tools</div>
            <h2 class="section-title">Play with the ideas directly</h2>
          </div>
          <a class="btn" href="{LEARN_URL}practice/">Practice problems →</a>
        </div>
        <div class="tool-row">{tool_cards}
        </div>
      </div>
    </section>

    <section class="section section-cta">
      <div class="container cta-inner">
        <h2 class="section-title">New here? Start with the introduction.</h2>
        <p class="section-sub">What an LLM is, and why understanding one needs this math. Then go straight to Track 1.</p>
        <div class="hero-actions">
          <a class="btn btn-primary" href="{LEARN_URL}">Start learning →</a>
          <a class="btn" href="{LEARN_URL}preface/">Read the introduction</a>
        </div>
      </div>
    </section>"""

    home_desc = (
        "Free, visual lessons on the math behind AI: from school arithmetic to linear algebra, calculus, "
        "probability, machine learning and how LLMs work. No install, no sign-up."
    )
    home_ld = [
        {
            "@context": "https://schema.org",
            "@type": "Organization",
            "@id": f"{SITE_URL}/#organization",
            "name": SITE_NAME,
            "url": f"{SITE_URL}/",
            "logo": f"{SITE_URL}/assets/logo-512.png",
            "description": home_desc,
            "sameAs": [
                LEARN_REPO,
                "https://github.com/martianacademy",
                "https://x.com/AcademyMartian",
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "@id": f"{SITE_URL}/#website",
            "name": SITE_NAME,
            "url": f"{SITE_URL}/",
            "inLanguage": "en",
            "description": home_desc,
            "publisher": {"@id": f"{SITE_URL}/#organization"},
        },
    ]
    (ROOT_DIR / "index.html").write_text(
        _page_shell(
            title="Martian Academy — Learn the Math Behind AI, Free and Visual",
            description=home_desc,
            canonical_path="/",
            og_type="website",
            json_ld=home_ld,
            body_html=home_body,
        ),
        encoding="utf-8",
    )

    # 4. Sitemap, Robots.txt, RSS 2.0 Feed, .nojekyll
    write_seo_feeds(ROOT_DIR, SITE_URL, SITE_NAME, posts)
    print(f"Built homepage ({len(tracks)} tracks, {sum(t['lessons'] for t in tracks)} lessons) and {len(posts)} unlinked articles -> {ROOT_DIR}")


if __name__ == "__main__":
    build_all()
