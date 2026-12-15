"""Sitemap (`sitemap.xml`), `robots.txt`, RSS 2.0 (`feed.xml`), and `.nojekyll` writers."""

from __future__ import annotations

from datetime import datetime, timezone
import html
from pathlib import Path
from typing import Any, Dict, List


def write_seo_feeds(root_dir: Path, site_url: str, site_name: str, posts: List[Dict[str, Any]]) -> None:
    """Write `sitemap.xml`, `robots.txt`, `feed.xml` (RSS 2.0), and `.nojekyll` to `root_dir`."""
    # Root sitemap = the learning homepage only. The older /articles/ pages stay published (no noindex)
    # but are deliberately left out; the course pages are in /learn/sitemap.xml (listed in robots.txt).
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    urls = [(f"{site_url}/", today, "1.0")]
    sitemap_items = "\n".join(
        f"  <url>\n    <loc>{loc}</loc>\n    <lastmod>{mod}</lastmod>\n    <priority>{prio}</priority>\n  </url>"
        for loc, mod, prio in urls
    )
    (root_dir / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_items}\n</urlset>\n',
        encoding="utf-8",
    )
    (root_dir / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {site_url}/sitemap.xml\nSitemap: {site_url}/learn/sitemap.xml\n",  # /learn/ = martianacademy/learn repo
        encoding="utf-8",
    )

    rss_items = []
    for p in posts:
        link = f"{site_url}/articles/{p['slug']}/"
        pub_rfc = datetime.strptime(p["date"], "%Y-%m-%d").strftime("%a, %d %b %Y 00:00:00 +0000")
        rss_items.append(
            f"    <item>\n      <title>{html.escape(p['title'])}</title>\n      <link>{link}</link>\n"
            f'      <guid isPermaLink="true">{link}</guid>\n      <pubDate>{pub_rfc}</pubDate>\n'
            f"      <description>{html.escape(p['summary'])}</description>\n    </item>"
        )
    (root_dir / "feed.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0">\n  <channel>\n'
        f"    <title>{site_name} Engineering Journal</title>\n    <link>{site_url}/</link>\n"
        f"    <description>Problem and solution systems engineering notes from Martian Academy.</description>\n"
        f"    <language>en-us</language>\n{chr(10).join(rss_items)}\n  </channel>\n</rss>\n",
        encoding="utf-8",
    )
    (root_dir / ".nojekyll").write_text("", encoding="utf-8")
