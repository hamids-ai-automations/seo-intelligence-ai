"""HTML -> PageFacts extraction.

Pure functions over a BeautifulSoup tree: no network, no Streamlit, no database.
That keeps the parsing rules unit-testable with inline HTML fixtures, which is how
the sample-site regression tests work.
"""

from __future__ import annotations

import json
import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from modules.models import PageFacts

GENERIC_ANCHORS = frozenset(
    {
        "click here",
        "here",
        "read more",
        "learn more",
        "more",
        "this link",
        "link",
        "website",
        "see more",
        "details",
        ">>",
        ">",
    }
)

_WORD_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9'\-]*")
_WS_RE = re.compile(r"\s+")

# Visible text is kept on PageFacts so density and readability can be measured
# later without re-parsing. 20k characters is far more than any single audit
# needs and keeps the serialised audit JSON small.
MAX_STORED_TEXT_CHARS = 20_000


def squash(text: str) -> str:
    return _WS_RE.sub(" ", (text or "")).strip()


def count_words(text: str) -> int:
    return len(_WORD_RE.findall(text or ""))


def _serialise(element) -> str:
    return element.decode() if hasattr(element, "decode") else ""


def parse_html(
    html: str,
    *,
    url: str,
    final_url: str = "",
    status_code: int = 200,
    html_bytes: int | None = None,
    source: str = "live",
) -> PageFacts:
    """Extract every fact the audit rules need from a single HTML document."""
    soup = BeautifulSoup(html or "", "html.parser")

    title = squash(soup.title.get_text()) if soup.title and soup.title.string else ""
    if not title and soup.title:
        title = squash(soup.title.get_text())

    def _meta(*names: str) -> str:
        for name in names:
            tag = soup.find("meta", attrs={"name": name}) or soup.find("meta", attrs={"property": name})
            if tag and tag.get("content"):
                return squash(tag["content"])
        return ""

    meta_description = _meta("description") or _meta("og:description", "twitter:description")
    meta_robots = _meta("robots", "googlebot")

    canonical = ""
    link_canonical = soup.find("link", rel=lambda value: value and "canonical" in value)
    if link_canonical and link_canonical.get("href"):
        canonical = squash(link_canonical["href"])

    lang = squash(soup.html.get("lang", "")) if soup.html else ""
    viewport = _meta("viewport")

    headings: list[tuple[int, str]] = []
    for level in range(1, 7):
        for node in soup.find_all(f"h{level}"):
            text = squash(node.get_text())
            if text:
                headings.append((level, text))
    h1 = tuple(text for level, text in headings if level == 1)

    images: list[tuple[str, str]] = []
    for node in soup.find_all("img"):
        images.append((squash(node.get("src", "")), squash(node.get("alt", ""))))

    links: list[tuple[str, str]] = []
    generic_anchor_text = 0
    for node in soup.find_all("a", href=True):
        text = squash(node.get_text())
        href = squash(node["href"])
        links.append((href, text))
        if text.lower() in GENERIC_ANCHORS:
            generic_anchor_text += 1

    jsonld_blocks = 0
    for node in soup.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            json.loads(node.string or node.get_text() or "{}")
        except (json.JSONDecodeError, TypeError):
            continue
        jsonld_blocks += 1

    forms = len(soup.find_all("form"))

    labelled_ids: set[str] = set()
    for label in soup.find_all("label"):
        if label.get("for"):
            labelled_ids.add(squash(label["for"]))
    unlabeled_inputs = 0
    for node in soup.find_all(["input", "select", "textarea"]):
        if node.get("type", "").lower() in {"hidden", "submit", "button", "reset", "image"}:
            continue
        has_label = (
            bool(node.get("aria-label"))
            or bool(node.get("aria-labelledby"))
            or squash(node.get("id", "")) in labelled_ids
            or bool(node.find_parent("label"))
        )
        if not has_label:
            unlabeled_inputs += 1

    untitled_iframes = sum(1 for node in soup.find_all("iframe") if not squash(node.get("title", "")))

    social_tags = sum(
        1
        for node in soup.find_all("meta")
        if str(node.get("property", "")).lower().startswith("og:")
        or str(node.get("name", "")).lower().startswith("twitter:")
    )

    landmarks = 0
    for tag in ("header", "nav", "main", "footer", "aside"):
        landmarks += len(soup.find_all(tag))
    landmarks += len(soup.find_all(attrs={"role": ["main", "navigation", "banner", "contentinfo"]}))

    for node in soup(["script", "style", "noscript", "template"]):
        node.decompose()
    body_text = squash(soup.get_text(" "))
    word_count = count_words(body_text)

    raw_bytes = html_bytes if html_bytes is not None else len((html or "").encode("utf-8", errors="replace"))
    ratio = 0.0 if raw_bytes <= 0 else round(100.0 * len(body_text.encode("utf-8")) / raw_bytes, 1)

    resolved_final = final_url or url
    return PageFacts(
        url=url,
        final_url=resolved_final,
        status_code=status_code,
        html_bytes=raw_bytes,
        title=title,
        meta_description=meta_description,
        meta_robots=meta_robots,
        canonical=canonical,
        lang=lang,
        viewport=viewport,
        h1=h1,
        headings=tuple(headings),
        images=tuple(images),
        links=tuple(links),
        jsonld_blocks=jsonld_blocks,
        forms=forms,
        unlabeled_inputs=unlabeled_inputs,
        untitled_iframes=untitled_iframes,
        generic_anchor_text=generic_anchor_text,
        social_tags=social_tags,
        landmarks=landmarks,
        word_count=word_count,
        text_html_ratio=ratio,
        has_https=urlparse(resolved_final).scheme == "https",
        body_text=body_text[:MAX_STORED_TEXT_CHARS],
        source=source,
    )


def absolute_links(facts: PageFacts, limit: int = 25) -> list[str]:
    """Resolve crawl targets (used by the crawlability panel and internal link ideas)."""
    base = facts.final_url or facts.url
    out: list[str] = []
    for href, _text in facts.links:
        if href.startswith(("mailto:", "tel:", "javascript:", "#")):
            continue
        resolved = urljoin(base, href)
        if urlparse(resolved).scheme not in {"http", "https"}:
            continue
        if resolved not in out:
            out.append(resolved)
        if len(out) >= limit:
            break
    return out
