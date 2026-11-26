"""Zero-dependency Markdown & frontmatter parser for Martian Academy static SEO articles."""

from __future__ import annotations

import html
import json
import re
from typing import Any, Dict, List, Tuple


def parse_frontmatter(raw_text: str) -> Tuple[Dict[str, Any], str]:
    """Parse leading `---` frontmatter block and return `(metadata, markdown_body)`."""
    if not raw_text.startswith("---\n"):
        return {}, raw_text
    end_idx = raw_text.find("\n---\n", 4)
    if end_idx == -1:
        return {}, raw_text

    fm_block = raw_text[4:end_idx]
    body = raw_text[end_idx + 5 :].strip()
    meta: Dict[str, Any] = {}
    for line in fm_block.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, val = line.split(":", 1)
        key = key.strip()
        val = val.strip()
        if val.startswith("[") and val.endswith("]"):
            try:
                meta[key] = json.loads(val)
                continue
            except json.JSONDecodeError:
                pass
        meta[key] = val.strip('"').strip("'")
    return meta, body


def _slugify(text: str) -> str:
    cleaned = re.sub(r"<[^>]+>", "", text.lower())
    cleaned = re.sub(r"[^a-z0-9]+", "-", cleaned).strip("-")
    return cleaned or "section"


def render_inline(text: str) -> str:
    """Convert inline images, code spans, links, bold, and italic into safe semantic HTML."""
    # Extract inline code spans first so inner characters are never mutated
    code_slots: List[str] = []

    def _stash_code(match: re.Match[str]) -> str:
        idx = len(code_slots)
        code_slots.append(f"<code>{html.escape(match.group(1))}</code>")
        return f"\x00CODE{idx}\x00"

    work = re.sub(r"`([^`]+)`", _stash_code, text)
    work = html.escape(work, quote=False)

    # Images: ![alt](src)
    work = re.sub(
        r"!\[([^\]]*)\]\(([^)]+)\)",
        lambda m: f'<img src="{html.escape(m.group(2), quote=True)}" alt="{html.escape(m.group(1), quote=True)}" loading="lazy" />',
        work,
    )
    # Links: [label](href)
    def _link_repl(m: re.Match[str]) -> str:
        label = m.group(1)
        href = html.escape(m.group(2), quote=True)
        rel = ' rel="noopener"' if href.startswith("http") else ""
        return f'<a href="{href}"{rel}>{label}</a>'

    work = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _link_repl, work)
    # Bold & italic
    work = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", work)
    work = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", work)

    for idx, slot_html in enumerate(code_slots):
        work = work.replace(f"\x00CODE{idx}\x00", slot_html)
    return work


def markdown_to_html(md_text: str) -> str:
    """Render Markdown blocks (headings, code blocks, GFM tables, lists, quotes, paragraphs)."""
    lines = md_text.splitlines()
    out: List[str] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            code_lines: List[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # consume closing fence
            cls = f' class="language-{html.escape(lang, quote=True)}"' if lang else ""
            out.append(f"<pre><code{cls}>{html.escape(chr(10).join(code_lines))}</code></pre>")
            continue

        # Headings
        h_match = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if h_match:
            level = len(h_match.group(1))
            inner = render_inline(h_match.group(2).strip())
            sec_id = _slugify(inner)
            out.append(f'<h{level} id="{sec_id}">{inner}</h{level}>')
            i += 1
            continue

        # GFM Table
        if "|" in stripped and (i + 1) < n and re.match(r"^\|?[\s:\-\|]+\|?$", lines[i + 1].strip()):
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2  # skip header + separator
            rows: List[List[str]] = []
            while i < n and "|" in lines[i].strip() and lines[i].strip():
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            thead = "".join(f"<th>{render_inline(h)}</th>" for h in headers)
            tbody_rows = []
            for r in rows:
                cells = "".join(f"<td>{render_inline(c)}</td>" for c in r)
                tbody_rows.append(f"<tr>{cells}</tr>")
            out.append(
                f'<div class="table-wrap"><table><thead><tr>{thead}</tr></thead>'
                f'<tbody>{"".join(tbody_rows)}</tbody></table></div>'
            )
            continue

        # Blockquote
        if stripped.startswith(">"):
            q_lines: List[str] = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append(f"<blockquote><p>{render_inline(' '.join(q_lines))}</p></blockquote>")
            continue

        # Unordered list
        if re.match(r"^[-*]\s+", stripped):
            items: List[str] = []
            while i < n and re.match(r"^[-*]\s+", lines[i].strip()):
                item_txt = re.sub(r"^[-*]\s+", "", lines[i].strip())
                items.append(f"<li>{render_inline(item_txt)}</li>")
                i += 1
            out.append(f'<ul>{"".join(items)}</ul>')
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                item_txt = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                items.append(f"<li>{render_inline(item_txt)}</li>")
                i += 1
            out.append(f'<ol>{"".join(items)}</ol>')
            continue

        # Paragraph
        para_lines: List[str] = []
        while (
            i < n
            and lines[i].strip()
            and not lines[i].strip().startswith(("```", "#", ">", "- ", "* "))
            and not re.match(r"^\d+\.\s+", lines[i].strip())
        ):
            para_lines.append(lines[i].strip())
            i += 1
        out.append(f"<p>{render_inline(' '.join(para_lines))}</p>")

    return "\n".join(out)


def estimate_reading_minutes(md_text: str) -> int:
    words = len(re.findall(r"\S+", md_text))
    return max(2, round(words / 215))
