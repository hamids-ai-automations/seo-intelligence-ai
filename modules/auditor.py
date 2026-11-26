"""The audit rulebook: 6 categories, 100 points, 31 explicit rules.

Every rule declares its own point value, and each category's rules add up exactly
to that category's weight in ``modules.config.CATEGORY_WEIGHTS``. ``tests/test_scoring.py``
asserts that invariant, so adding a rule without re-balancing the model fails CI
instead of silently changing what "80/100" means.

Rules are pure functions of ``PageFacts`` + ``AuditContext``. No I/O happens here.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import urlparse

from modules.config import (
    CATEGORY_LABELS,
    CATEGORY_ORDER,
    CATEGORY_WEIGHTS,
    CONTENT_MIN_WORDS,
    GRADE_THRESHOLDS,
    META_MAX,
    META_MIN,
    TEXT_HTML_RATIO_TARGET,
    TITLE_MAX,
    TITLE_MIN,
)
from modules.models import AuditResult, CategoryScore, Finding, PageFacts, PageSpeedResult
from modules.parser import squash

EvaluateFn = Callable[[PageFacts, "AuditContext"], tuple[str, str, str]]
# Returns (status, detail, evidence) where status is one of pass | warn | fail | skip.


@dataclass(frozen=True, slots=True)
class AuditContext:
    target_keyword: str = ""
    robots_status: str = "unknown"  # allowed | blocked | missing | unknown
    robots_note: str = ""
    sitemap_available: bool = False
    sitemap_note: str = ""
    pagespeed: PageSpeedResult | None = None


@dataclass(frozen=True, slots=True)
class Rule:
    rule_id: str
    category: str
    severity: str
    points: float
    title: str
    recommendation: str
    evaluate: EvaluateFn
    reference: str = ""


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def _keyword_tokens(keyword: str) -> list[str]:
    return [token for token in re.split(r"[^a-z0-9]+", keyword.lower()) if len(token) > 2]


def _contains_keyword(haystack: str, keyword: str) -> bool:
    if not keyword.strip():
        return False
    return keyword.strip().lower() in (haystack or "").lower()


def _density(facts: PageFacts, keyword: str) -> float:
    """Keyword density as a (slightly conservative) percentage of body words.

    Occurrences are counted in the stored visible text, then multiplied by the
    number of significant tokens in the phrase so a two-word keyword is not
    under-counted when only the exact phrase appears.
    """
    phrase = squash(keyword).lower()
    if not phrase or facts.word_count <= 0:
        return 0.0
    haystack = (facts.body_text or "").lower()
    occurrences = haystack.count(phrase) if haystack else 0
    if occurrences == 0:
        return 0.0
    tokens = _keyword_tokens(phrase)
    return 100.0 * occurrences * max(len(tokens), 1) / max(facts.word_count, 1)


# ---------------------------------------------------------------------------
# Technical SEO — 25 points
# ---------------------------------------------------------------------------


def _tech_https(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    if facts.has_https:
        return "pass", "The document is served over HTTPS.", urlparse(facts.final_url).scheme
    return (
        "fail",
        "The document is served over plain HTTP. HTTPS is a confirmed ranking signal and a "
        "precondition for HTTP/2, service workers and secure cookies.",
        facts.final_url,
    )


def _tech_canonical(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    if not facts.canonical:
        return (
            "fail",
            "No rel=canonical link element was found, so protocol/host/tracking variants can "
            "compete with this URL as duplicate documents.",
            "missing <link rel='canonical'>",
        )
    canonical_host = urlparse(facts.canonical).netloc.lower()
    page_host = urlparse(facts.final_url).netloc.lower()
    if canonical_host and page_host and canonical_host != page_host:
        return (
            "warn",
            "The canonical points at a different host than the audited URL; confirm that is the "
            "intended consolidation target before launch.",
            f"{facts.canonical} vs {facts.final_url}",
        )
    return "pass", "A self-referencing canonical is declared.", facts.canonical


def _tech_robots_meta(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    value = (facts.meta_robots or "").lower()
    if "noindex" in value or "none" in value:
        return (
            "fail",
            "The page carries a noindex directive. Nothing else in this report will move "
            "rankings until that directive is removed.",
            f'meta robots = "{facts.meta_robots}"',
        )
    if "nofollow" in value:
        return (
            "warn",
            "The page is indexable but its outbound links are all nofollow.",
            f'meta robots = "{facts.meta_robots}"',
        )
    return "pass", "No blocking robots directive is present on the page.", facts.meta_robots or "(none)"


def _tech_viewport(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    if facts.viewport:
        return "pass", "A responsive viewport declaration is present.", facts.viewport
    return (
        "fail",
        "No viewport meta tag was found; mobile browsers fall back to a 980px virtual viewport "
        "and scale the page down, which hurts mobile usability and Core Web Vitals.",
        "missing <meta name='viewport'>",
    )


def _tech_structured_data(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    if facts.jsonld_blocks > 0:
        return (
            "pass",
            f"{facts.jsonld_blocks} valid JSON-LD block(s) found.",
            f"{facts.jsonld_blocks} block(s)",
        )
    return (
        "warn",
        "No valid JSON-LD structured data was found. Adding Article, Product or FAQ markup "
        "makes rich results eligible.",
        "no application/ld+json",
    )


def _tech_lang(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    if facts.lang:
        return "pass", "The document declares a language.", f'lang="{facts.lang}"'
    return (
        "warn",
        "The <html> element has no lang attribute, which weakens language targeting and screen "
        "reader pronunciation.",
        "missing <html lang>",
    )


# ---------------------------------------------------------------------------
# On-page — 25 points
# ---------------------------------------------------------------------------


def _onpage_title_present(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    if facts.title:
        return "pass", "A title element is present.", facts.title
    return (
        "fail",
        "The document has no <title>. This is the single strongest on-page signal.",
        "missing <title>",
    )


def _onpage_title_length(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    length = len(facts.title)
    if TITLE_MIN <= length <= TITLE_MAX:
        return (
            "pass",
            f"Title length {length} characters sits inside the {TITLE_MIN}-{TITLE_MAX} range.",
            facts.title,
        )
    if length == 0:
        return "fail", "No title to measure.", ""
    if length < TITLE_MIN:
        return (
            "warn",
            f"Title is {length} characters; under {TITLE_MIN} it usually leaves usable SERP space unused.",
            facts.title,
        )
    return (
        "warn",
        f"Title is {length} characters; beyond about {TITLE_MAX} Google truncates it in results.",
        facts.title,
    )


def _onpage_meta_present(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    if facts.meta_description:
        return "pass", "A meta description is present.", facts.meta_description
    return (
        "fail",
        "No meta description. Google will synthesise a snippet, giving you no control over the "
        "click-through promise.",
        "missing <meta name='description'>",
    )


def _onpage_meta_length(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    length = len(facts.meta_description)
    if META_MIN <= length <= META_MAX:
        return "pass", f"Description length {length} sits inside the {META_MIN}-{META_MAX} range.", ""
    if length == 0:
        return "skip", "No description to measure.", ""
    return (
        "warn",
        f"Description is {length} characters ({META_MIN}-{META_MAX} recommended); expect truncation "
        "or a thin snippet.",
        facts.meta_description,
    )


def _onpage_single_h1(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    count = len(facts.h1)
    if count == 1:
        return "pass", "Exactly one H1 is present.", facts.h1[0]
    if count == 0:
        return "fail", "No H1 was found; the page has no top-level topical statement.", "0 H1"
    return (
        "warn",
        f"{count} H1 elements found. Multiple H1s dilute the topical signal; demote all but one to H2.",
        " | ".join(facts.h1[:4]),
    )


def _onpage_heading_hierarchy(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    levels = [level for level, _text in facts.headings]
    if not levels:
        return "fail", "No headings at all were found; the document has no outline.", "0 headings"
    skipped = [(levels[i - 1], levels[i]) for i in range(1, len(levels)) if levels[i] - levels[i - 1] > 1]
    if skipped:
        pairs = ", ".join(f"H{a}->H{b}" for a, b in skipped[:3])
        return "warn", f"Heading levels skip a step ({pairs}); keep the outline sequential.", pairs
    outline = " / ".join(f"H{level}" for level in levels[:8])
    return "pass", f"{len(levels)} headings in a sequential outline.", outline


def _onpage_social_tags(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    if facts.social_tags >= 2:
        return (
            "pass",
            f"{facts.social_tags} Open Graph / Twitter meta tags found.",
            f"{facts.social_tags} tags",
        )
    if facts.social_tags == 1:
        return "warn", "Only one social meta tag found; add og:title and og:description.", "1 tag"
    return "warn", "No Open Graph or Twitter meta tags; shared links render without a preview card.", "0 tags"


# ---------------------------------------------------------------------------
# Content — 20 points
# ---------------------------------------------------------------------------


def _content_word_count(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    count = facts.word_count
    if count >= CONTENT_MIN_WORDS:
        return "pass", f"{count} words of body copy.", f"{count} words"
    if count >= CONTENT_MIN_WORDS // 2:
        return (
            "warn",
            f"{count} words is thin for a competitive commercial query (target {CONTENT_MIN_WORDS}+).",
            f"{count} words",
        )
    return (
        "fail",
        f"Only {count} words of body copy. Pages this thin rarely satisfy intent on commercial "
        f"queries; {CONTENT_MIN_WORDS}+ is the working baseline.",
        f"{count} words",
    )


def _content_text_ratio(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    ratio = facts.text_html_ratio
    if ratio >= TEXT_HTML_RATIO_TARGET:
        return "pass", f"Text accounts for {ratio}% of the HTML payload.", f"{ratio}%"
    return (
        "warn",
        f"Text is only {ratio}% of the HTML payload (target {TEXT_HTML_RATIO_TARGET}%+). Heavy "
        "markup relative to copy suggests template bloat or thin content.",
        f"{ratio}%",
    )


def _content_keyword_title(facts: PageFacts, ctx: AuditContext) -> tuple[str, str, str]:
    if not ctx.target_keyword.strip():
        return "skip", "No target keyword supplied, so keyword checks are skipped.", ""
    if _contains_keyword(facts.title, ctx.target_keyword):
        return "pass", "Target keyword appears in the title.", facts.title
    return (
        "warn",
        f"'{ctx.target_keyword}' does not appear in the title.",
        facts.title,
    )


def _content_keyword_h1(facts: PageFacts, ctx: AuditContext) -> tuple[str, str, str]:
    if not ctx.target_keyword.strip():
        return "skip", "No target keyword supplied.", ""
    if any(_contains_keyword(text, ctx.target_keyword) for text in facts.h1):
        return "pass", "Target keyword appears in the H1.", facts.h1[0] if facts.h1 else ""
    return "warn", f"'{ctx.target_keyword}' does not appear in any H1.", " | ".join(facts.h1[:2])


def _content_keyword_description(facts: PageFacts, ctx: AuditContext) -> tuple[str, str, str]:
    if not ctx.target_keyword.strip():
        return "skip", "No target keyword supplied.", ""
    if _contains_keyword(facts.meta_description, ctx.target_keyword):
        return "pass", "Target keyword appears in the meta description.", ""
    return "warn", f"'{ctx.target_keyword}' does not appear in the meta description.", facts.meta_description


def _content_keyword_density(facts: PageFacts, ctx: AuditContext) -> tuple[str, str, str]:
    if not ctx.target_keyword.strip():
        return "skip", "No target keyword supplied.", ""
    density = _density(facts, ctx.target_keyword)
    if 0.4 <= density <= 2.8:
        return "pass", f"Keyword density {density:.2f}% is inside the natural range.", f"{density:.2f}%"
    if density < 0.4:
        return (
            "warn",
            f"Keyword density {density:.2f}% is low. Use the term in headings and the first "
            "paragraph rather than adding repetitions.",
            f"{density:.2f}%",
        )
    return (
        "warn",
        f"Keyword density {density:.2f}% is high enough to read as stuffing.",
        f"{density:.2f}%",
    )


# ---------------------------------------------------------------------------
# Performance — 15 points
# ---------------------------------------------------------------------------


def _metric(ctx: AuditContext, key: str) -> float | None:
    if not ctx.pagespeed:
        return None
    value = ctx.pagespeed.metrics.get(key)
    return None if value is None else float(value)


def _perf_lcp(_facts: PageFacts, ctx: AuditContext) -> tuple[str, str, str]:
    lcp = _metric(ctx, "LCP")
    if lcp is None:
        return "skip", "No LCP measurement available.", ""
    if lcp <= 2500:
        return "pass", f"LCP {lcp:.0f} ms is in the good band (<= 2500 ms).", f"{lcp:.0f} ms"
    if lcp <= 4000:
        return "warn", f"LCP {lcp:.0f} ms needs improvement (2500-4000 ms).", f"{lcp:.0f} ms"
    return (
        "fail",
        f"LCP {lcp:.0f} ms is poor (> 4000 ms). Preload the hero image, remove render-blocking "
        "CSS and serve responsive sources.",
        f"{lcp:.0f} ms",
    )


def _perf_cls(_facts: PageFacts, ctx: AuditContext) -> tuple[str, str, str]:
    cls = _metric(ctx, "CLS")
    if cls is None:
        return "skip", "No CLS measurement available.", ""
    if cls <= 0.1:
        return "pass", f"CLS {cls:.3f} is in the good band (<= 0.1).", f"{cls:.3f}"
    if cls <= 0.25:
        return "warn", f"CLS {cls:.3f} needs improvement (0.1-0.25).", f"{cls:.3f}"
    return (
        "fail",
        f"CLS {cls:.3f} is poor (> 0.25). Reserve space for media and ads and avoid injecting "
        "content above existing elements.",
        f"{cls:.3f}",
    )


def _perf_inp(_facts: PageFacts, ctx: AuditContext) -> tuple[str, str, str]:
    inp = _metric(ctx, "INP")
    label = "INP"
    if inp is None:
        inp = _metric(ctx, "TBT")
        label = "TBT"
    if inp is None:
        return "skip", "No responsiveness metric available.", ""
    good, poor = (200.0, 500.0) if label == "INP" else (200.0, 600.0)
    if inp <= good:
        return "pass", f"{label} {inp:.0f} ms is in the good band.", f"{inp:.0f} ms"
    if inp <= poor:
        return "warn", f"{label} {inp:.0f} ms needs improvement.", f"{inp:.0f} ms"
    return (
        "fail",
        f"{label} {inp:.0f} ms is poor; break up long tasks and defer non-critical JavaScript.",
        f"{inp:.0f} ms",
    )


def _perf_page_weight(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    kb = facts.html_bytes / 1024.0
    if kb <= 300:
        return "pass", f"HTML document is {kb:.0f} KB.", f"{kb:.0f} KB"
    if kb <= 800:
        return "warn", f"HTML document is {kb:.0f} KB; trim inline markup where possible.", f"{kb:.0f} KB"
    return (
        "fail",
        f"HTML document is {kb:.0f} KB before any subresource loads, which usually means inline "
        "base64 assets or an over-nested template.",
        f"{kb:.0f} KB",
    )


# ---------------------------------------------------------------------------
# Accessibility — 10 points
# ---------------------------------------------------------------------------


def _a11y_image_alt(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    total = len(facts.images)
    if total == 0:
        return "pass", "No images on the page, so no alt coverage gap.", "0 images"
    missing = [src for src, alt in facts.images if not alt.strip()]
    coverage = 100.0 * (total - len(missing)) / total
    evidence = f"{len(missing)}/{total} images without alt ({coverage:.0f}% covered)"
    if not missing:
        return "pass", f"All {total} images declare alt text.", evidence
    if coverage >= 80:
        return "warn", f"{len(missing)} of {total} images have no alt attribute.", evidence
    return (
        "fail",
        f"{len(missing)} of {total} images have no alt attribute; screen readers announce the file "
        "name instead.",
        evidence,
    )


def _a11y_form_labels(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    if facts.forms == 0:
        return "pass", "No forms on the page.", "0 forms"
    if facts.unlabeled_inputs == 0:
        return "pass", "Every form control has an accessible label.", f"{facts.forms} form(s)"
    return (
        "fail",
        f"{facts.unlabeled_inputs} form control(s) have no label, aria-label or wrapping label.",
        f"{facts.unlabeled_inputs} unlabeled control(s)",
    )


def _a11y_anchor_text(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    if facts.generic_anchor_text == 0:
        return "pass", "No generic anchor text such as 'click here' was found.", "0 generic anchors"
    return (
        "warn",
        f"{facts.generic_anchor_text} link(s) use generic anchor text; descriptive anchors help both "
        "screen readers and internal linking.",
        f"{facts.generic_anchor_text} generic anchor(s)",
    )


def _a11y_iframe_title(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    if facts.untitled_iframes == 0:
        return "pass", "Every iframe has a title attribute.", "0 untitled iframes"
    return (
        "warn",
        f"{facts.untitled_iframes} iframe(s) have no title attribute.",
        f"{facts.untitled_iframes} untitled iframe(s)",
    )


def _a11y_landmarks(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    if facts.landmarks >= 2:
        return "pass", f"{facts.landmarks} landmark region(s) found.", f"{facts.landmarks} landmarks"
    if facts.landmarks == 1:
        return (
            "warn",
            "Only one landmark region; add main/nav landmarks so screen readers can skip sections.",
            "1 landmark",
        )
    return (
        "warn",
        "No landmark regions (header/main/nav/footer) found; navigation relies on div soup.",
        "0 landmarks",
    )


# ---------------------------------------------------------------------------
# Crawlability — 5 points
# ---------------------------------------------------------------------------


def _crawl_robots(_facts: PageFacts, ctx: AuditContext) -> tuple[str, str, str]:
    if ctx.robots_status == "allowed":
        return "pass", "robots.txt is reachable and does not block this URL.", ctx.robots_note
    if ctx.robots_status == "missing":
        return "pass", "No robots.txt is published; crawling is unrestricted by default.", ctx.robots_note
    if ctx.robots_status == "blocked":
        return (
            "fail",
            "robots.txt disallows this path, so crawlers are instructed not to fetch it.",
            ctx.robots_note,
        )
    return "skip", "robots.txt could not be checked (offline or blocked network).", ctx.robots_note


def _crawl_sitemap(_facts: PageFacts, ctx: AuditContext) -> tuple[str, str, str]:
    if ctx.sitemap_available:
        return "pass", "An XML sitemap is declared or reachable.", ctx.sitemap_note
    return (
        "warn",
        "No sitemap reference was found in robots.txt and /sitemap.xml did not resolve.",
        ctx.sitemap_note,
    )


def _crawl_internal_links(facts: PageFacts, _ctx: AuditContext) -> tuple[str, str, str]:
    internal = facts.internal_links
    if internal >= 3:
        return "pass", f"{internal} internal link(s) discovered on the page.", f"{internal} internal links"
    if internal >= 1:
        return (
            "warn",
            f"Only {internal} internal link(s); thin internal linking slows discovery.",
            f"{internal}",
        )
    return (
        "fail",
        "No internal links found, which leaves the page as a crawl dead end.",
        "0 internal links",
    )


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

RULES: tuple[Rule, ...] = (
    # Technical — 25
    Rule(
        "tech_https",
        "technical",
        "critical",
        5,
        "HTTPS enforced",
        "Serve the site over HTTPS and redirect HTTP with a 301.",
        _tech_https,
        "Google: HTTPS as a ranking signal",
    ),
    Rule(
        "tech_canonical",
        "technical",
        "high",
        4,
        "Canonical URL declared",
        "Add a self-referencing <link rel='canonical'> to every indexable URL.",
        _tech_canonical,
        "Google Search Central: consolidate duplicate URLs",
    ),
    Rule(
        "tech_robots_meta",
        "technical",
        "critical",
        8,
        "Indexable by crawlers",
        "Remove the noindex directive once the page is ready to rank.",
        _tech_robots_meta,
        "Google: robots meta tag and X-Robots-Tag",
    ),
    Rule(
        "tech_viewport",
        "technical",
        "high",
        3,
        "Responsive viewport",
        "Add <meta name='viewport' content='width=device-width, initial-scale=1'>.",
        _tech_viewport,
        "web.dev: viewport meta tag",
    ),
    Rule(
        "tech_structured_data",
        "technical",
        "medium",
        3,
        "Structured data present",
        "Add JSON-LD for the page type (Article, Product, FAQPage).",
        _tech_structured_data,
        "schema.org + Google rich results",
    ),
    Rule(
        "tech_lang",
        "technical",
        "medium",
        2,
        "Document language",
        "Set the lang attribute on <html>.",
        _tech_lang,
        "WCAG 3.1.1 Language of Page",
    ),
    # On-page — 25
    Rule(
        "onpage_title_present",
        "on_page",
        "critical",
        6,
        "Title tag present",
        "Write a unique <title> for every URL.",
        _onpage_title_present,
        "Google: title links",
    ),
    Rule(
        "onpage_title_length",
        "on_page",
        "medium",
        3,
        "Title length in range",
        f"Keep titles between {TITLE_MIN} and {TITLE_MAX} characters.",
        _onpage_title_length,
        "SERP pixel-width guidance",
    ),
    Rule(
        "onpage_meta_present",
        "on_page",
        "high",
        6,
        "Meta description present",
        "Write a description that promises the outcome the query asks for.",
        _onpage_meta_present,
        "Google: meta description",
    ),
    Rule(
        "onpage_meta_length",
        "on_page",
        "low",
        2,
        "Description length in range",
        f"Aim for {META_MIN}-{META_MAX} characters.",
        _onpage_meta_length,
        "SERP snippet truncation",
    ),
    Rule(
        "onpage_single_h1",
        "on_page",
        "high",
        4,
        "Single H1",
        "Keep one H1 per page and demote the rest.",
        _onpage_single_h1,
        "Document outline semantics",
    ),
    Rule(
        "onpage_heading_hierarchy",
        "on_page",
        "low",
        2,
        "Sequential heading outline",
        "Do not skip heading levels; H2 follows H1.",
        _onpage_heading_hierarchy,
        "WCAG 1.3.1 Info and Relationships",
    ),
    Rule(
        "onpage_social_tags",
        "on_page",
        "low",
        2,
        "Social preview metadata",
        "Declare og:title and og:description for share cards.",
        _onpage_social_tags,
        "Open Graph protocol",
    ),
    # Content — 20
    Rule(
        "content_word_count",
        "content",
        "high",
        6,
        "Sufficient body copy",
        f"Expand to at least {CONTENT_MIN_WORDS} words of substantive copy.",
        _content_word_count,
        "Content depth vs query intent",
    ),
    Rule(
        "content_text_ratio",
        "content",
        "medium",
        4,
        "Text-to-HTML ratio",
        "Reduce template markup or add real copy; target 15%+ text.",
        _content_text_ratio,
        "Thin-content heuristics",
    ),
    Rule(
        "content_keyword_title",
        "content",
        "medium",
        3,
        "Keyword in title",
        "Work the primary keyword into the title naturally.",
        _content_keyword_title,
        "On-page targeting",
    ),
    Rule(
        "content_keyword_h1",
        "content",
        "low",
        2,
        "Keyword in H1",
        "Use the primary keyword in the H1.",
        _content_keyword_h1,
        "On-page targeting",
    ),
    Rule(
        "content_keyword_description",
        "content",
        "low",
        2,
        "Keyword in description",
        "Mention the primary keyword in the meta description.",
        _content_keyword_description,
        "On-page targeting",
    ),
    Rule(
        "content_keyword_density",
        "content",
        "medium",
        3,
        "Natural keyword density",
        "Use the term in headings and the intro; avoid repetition for its own sake.",
        _content_keyword_density,
        "Keyword stuffing guidance",
    ),
    # Performance — 15
    Rule(
        "perf_lcp",
        "performance",
        "high",
        5,
        "LCP within 2.5 s",
        "Preload the LCP resource and remove render-blocking CSS.",
        _perf_lcp,
        "web.dev: Core Web Vitals thresholds",
    ),
    Rule(
        "perf_cls",
        "performance",
        "medium",
        4,
        "CLS under 0.1",
        "Reserve layout space for media, embeds and injected banners.",
        _perf_cls,
        "web.dev: CLS",
    ),
    Rule(
        "perf_inp",
        "performance",
        "medium",
        3,
        "Responsive to input",
        "Break up long tasks and defer non-critical JavaScript.",
        _perf_inp,
        "web.dev: INP",
    ),
    Rule(
        "perf_page_weight",
        "performance",
        "low",
        3,
        "Lean HTML payload",
        "Trim inline assets and nested markup.",
        _perf_page_weight,
        "Page weight budgets",
    ),
    # Accessibility — 10
    Rule(
        "a11y_image_alt",
        "accessibility",
        "high",
        4,
        "Image alt coverage",
        "Give every meaningful image descriptive alt text; alt='' for decorative.",
        _a11y_image_alt,
        "WCAG 1.1.1 Non-text Content",
    ),
    Rule(
        "a11y_form_labels",
        "accessibility",
        "high",
        2,
        "Labelled form controls",
        "Add a <label for>, aria-label or wrapping label to each control.",
        _a11y_form_labels,
        "WCAG 1.3.1 / 4.1.2",
    ),
    Rule(
        "a11y_anchor_text",
        "accessibility",
        "medium",
        2,
        "Descriptive anchor text",
        "Replace 'click here' with the destination's subject.",
        _a11y_anchor_text,
        "WCAG 2.4.4 Link Purpose",
    ),
    Rule(
        "a11y_iframe_title",
        "accessibility",
        "medium",
        1,
        "Titled iframes",
        "Add a title attribute describing the embedded content.",
        _a11y_iframe_title,
        "WCAG 4.1.2 Name, Role, Value",
    ),
    Rule(
        "a11y_landmarks",
        "accessibility",
        "low",
        1,
        "Semantic structure",
        "Use header/main/nav landmarks plus a heading outline.",
        _a11y_landmarks,
        "WCAG 1.3.1",
    ),
    # Crawlability — 5
    Rule(
        "crawl_robots",
        "crawlability",
        "high",
        2,
        "robots.txt allows the URL",
        "Publish robots.txt and make sure the audited path is not disallowed.",
        _crawl_robots,
        "robots.txt specification",
    ),
    Rule(
        "crawl_sitemap",
        "crawlability",
        "medium",
        2,
        "Sitemap declared",
        "Reference the XML sitemap from robots.txt.",
        _crawl_sitemap,
        "Google: sitemaps",
    ),
    Rule(
        "crawl_internal_links",
        "crawlability",
        "medium",
        1,
        "Internal links present",
        "Link to related pages with descriptive anchors.",
        _crawl_internal_links,
        "Internal linking fundamentals",
    ),
)

STATUS_MULTIPLIER: dict[str, float] = {"pass": 0.0, "warn": 0.5, "fail": 1.0, "skip": 0.0}

STATUS_LABELS: dict[str, str] = {
    "pass": "Pass",
    "warn": "Improve",
    "fail": "Fail",
    "skip": "Skipped",
}


def rules_for(category: str) -> tuple[Rule, ...]:
    return tuple(rule for rule in RULES if rule.category == category)


def category_point_totals() -> dict[str, float]:
    totals = dict.fromkeys(CATEGORY_ORDER, 0.0)
    for rule in RULES:
        totals[rule.category] = totals.get(rule.category, 0.0) + rule.points
    return totals


def evaluate_rules(facts: PageFacts, context: AuditContext) -> tuple[Finding, ...]:
    findings: list[Finding] = []
    for rule in RULES:
        status, detail, evidence = rule.evaluate(facts, context)
        findings.append(
            Finding(
                rule_id=rule.rule_id,
                category=rule.category,
                severity="info" if status == "pass" else rule.severity,
                title=rule.title,
                detail=detail,
                recommendation=rule.recommendation,
                points=rule.points,
                status=status,
                evidence=evidence,
                reference=rule.reference,
            )
        )
    return tuple(findings)


def score_findings(findings: tuple[Finding, ...]) -> tuple[CategoryScore, ...]:
    scores: list[CategoryScore] = []
    for category in CATEGORY_ORDER:
        weight = CATEGORY_WEIGHTS[category]
        relevant = [f for f in findings if f.category == category]
        deducted = sum(f.points * STATUS_MULTIPLIER.get(f.status, 1.0) for f in relevant)
        earned = max(0.0, weight - deducted)
        scores.append(
            CategoryScore(
                category=category,
                label=CATEGORY_LABELS[category],
                weight=weight,
                earned=round(earned, 1),
                findings_total=len(relevant),
                findings_failed=sum(1 for f in relevant if f.status in {"fail", "warn"}),
            )
        )
    return tuple(scores)


def grade_for(score: int, thresholds: tuple[tuple[int, str], ...]) -> str:
    for minimum, grade in thresholds:
        if score >= minimum:
            return grade
    return "F"


def normalise_score(findings: tuple[Finding, ...]) -> int:
    """Roll rule outcomes up to a 0-100 score, ignoring unmeasured rules.

    ``pass``/``warn``/``fail`` all count towards the denominator; ``skip`` rows
    carry no evidence, so they are dropped from both sides of the fraction. A
    full audit therefore behaves exactly like ``sum(category.earned)``, while a
    partial audit is scaled over the points that were measurable.
    """
    measured = [finding for finding in findings if finding.status != "skip"]
    measured_points = sum(finding.points for finding in measured)
    if not measured_points:
        return 0
    credit = sum(finding.points * (1.0 - STATUS_MULTIPLIER.get(finding.status, 1.0)) for finding in measured)
    return int(round(100.0 * credit / measured_points))


def build_audit(
    facts: PageFacts,
    *,
    target_keyword: str = "",
    context: AuditContext | None = None,
    pagespeed: PageSpeedResult | None = None,
) -> AuditResult:
    """Run every rule, roll scores up and return a render-ready audit.

    Skips are treated as *unmeasured* rather than free points: when a metric is
    unavailable (for example PageSpeed data was not collected) the total is
    rescaled over the points that could actually be checked, so a partial audit
    neither inflates nor punishes the score.
    """
    ctx = context or AuditContext(target_keyword=target_keyword)
    if pagespeed is not None and ctx.pagespeed is None:
        ctx = AuditContext(
            target_keyword=ctx.target_keyword,
            robots_status=ctx.robots_status,
            robots_note=ctx.robots_note,
            sitemap_available=ctx.sitemap_available,
            sitemap_note=ctx.sitemap_note,
            pagespeed=pagespeed,
        )

    findings = evaluate_rules(facts, ctx)
    categories = score_findings(findings)
    total = normalise_score(findings)
    total = max(0, min(100, total))

    return AuditResult(
        url=facts.final_url or facts.url,
        target_keyword=target_keyword,
        grade=grade_for(total, GRADE_THRESHOLDS),
        score=total,
        categories=categories,
        findings=findings,
        facts=facts,
        pagespeed=pagespeed,
        source=facts.source,
    )


def priority_score(finding: Finding) -> float:
    """Blend severity, category weight and point impact into one sortable number."""
    severity_rank = {"critical": 5, "high": 4, "medium": 3, "low": 2, "info": 1}.get(finding.severity, 0)
    weight_factor = CATEGORY_WEIGHTS.get(finding.category, 10) / 25.0
    status_factor = 1.0 if finding.status == "fail" else 0.6
    return round(severity_rank * finding.points * weight_factor * status_factor, 2)


def prioritise(findings: tuple[Finding, ...]) -> list[Finding]:
    actionable = [f for f in findings if f.is_actionable]
    return sorted(actionable, key=lambda f: (priority_score(f), f.rule_id), reverse=True)
