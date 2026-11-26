"""Content intelligence: briefs, title/meta suggestions, heading and readability checks.

Everything here is deterministic text processing — no network, no LLM. The AI
Assistant can refine a brief afterwards, but the brief itself must be reproducible
and testable.
"""

from __future__ import annotations

import re
import textwrap

from modules.models import ContentAnalysis, ContentBrief, HeadingIssue

_SENTENCE_SPLIT = re.compile(r"[.!?]+|\n+")
_WORD = re.compile(r"[A-Za-z0-9'\-]+")
_HEADING = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")

_VOWEL_GROUP = re.compile(r"[aeiouy]+", re.IGNORECASE)

# Flesch reading-ease reference points (Flesch, 1948).
_READABILITY_BANDS: tuple[tuple[float, str], ...] = (
    (80.0, "very easy"),
    (70.0, "easy"),
    (60.0, "plain"),
    (50.0, "fairly hard"),
    (30.0, "hard"),
    (0.0, "very hard"),
)

_TITLE_TEMPLATES: tuple[str, ...] = (
    "{kw}: A Practical Guide for {year}",
    "How to Choose {kw} Without Wasting Budget",
    "{kw} Explained: Benchmarks, Costs and Pitfalls",
    "The {kw} Checklist We Use on Every Audit",
    "{kw} vs Alternatives: What Actually Moves Rankings",
    "{kw}: 7 Decisions That Shape Your Results",
)

_META_TEMPLATES: tuple[str, ...] = (
    "{kw} without guesswork: benchmark data, cost ranges and the exact checklist we run on client sites. Read the {year} guide.",
    "Learn what {kw} really costs, which signals matter, and how to ship fixes in days. Practical guidance, no jargon.",
    "A founder-friendly breakdown of {kw}: what to measure first, what to ignore, and how to prove impact in 30 days.",
)

_PURPOSES: dict[str, str] = {
    "intro": "State the problem, promise the outcome, and answer the direct question in the first 60 words.",
    "what": "Define the concept, then contrast it with the two things readers usually confuse it with.",
    "why": "Explain the business consequence of getting this wrong, with one concrete example.",
    "how": "Give the step-by-step process with named tools and expected time per step.",
    "checklist": "List the checks as a copyable checklist so readers can act immediately.",
    "cost": "Share transparent cost ranges and what changes them.",
    "mistakes": "Name the three most common errors and the corrective action for each.",
    "proof": "Show a before/after measurement so the page earns trust.",
    "faq": "Answer the long-tail questions captured from the keyword plan.",
    "cta": "Offer one next step, matching the search intent of the primary keyword.",
}


def count_words(text: str) -> int:
    return len(_WORD.findall(text or ""))


def _count_syllables(word: str) -> int:
    word = word.lower().strip("'-")
    if not word:
        return 0
    if len(word) <= 3:
        return 1
    groups = _VOWEL_GROUP.findall(word)
    syllables = len(groups)
    if word.endswith("e") and not word.endswith(("le", "ee")) and syllables > 1:
        syllables -= 1
    return max(1, syllables)


def reading_ease(text: str) -> float:
    """Flesch reading ease: 206.835 - 1.015*(words/sentences) - 84.6*(syllables/words)."""
    words = _WORD.findall(text or "")
    if not words:
        return 0.0
    sentences = [chunk for chunk in _SENTENCE_SPLIT.split(text or "") if chunk.strip()]
    sentence_count = max(len(sentences), 1)
    syllables = sum(_count_syllables(word) for word in words)
    score = 206.835 - 1.015 * (len(words) / sentence_count) - 84.6 * (syllables / len(words))
    return round(max(0.0, min(100.0, score)), 1)


def readability_label(score: float) -> str:
    for minimum, label in _READABILITY_BANDS:
        if score >= minimum:
            return label
    return _READABILITY_BANDS[-1][1]


def keyword_density(text: str, keyword: str) -> float:
    words = max(count_words(text), 1)
    if not keyword.strip():
        return 0.0
    phrase = keyword.strip().lower()
    hits = len(re.findall(rf"\b{re.escape(phrase)}\b", (text or "").lower()))
    return round(hits * 100.0 * len(phrase.split()) / words, 2)


def parse_markdown_headings(markdown: str) -> list[tuple[int, str]]:
    headings: list[tuple[int, str]] = []
    for line in (markdown or "").splitlines():
        match = _HEADING.match(line)
        if match:
            headings.append((len(match.group(1)), match.group(2).strip()))
    return headings


def heading_issues(markdown: str) -> list[HeadingIssue]:
    headings = parse_markdown_headings(markdown)
    issues: list[HeadingIssue] = []
    h1 = [text for level, text in headings if level == 1]
    if not h1:
        issues.append(
            HeadingIssue(
                level=1, text="", issue="No H1 found - add exactly one H1 that states the page topic."
            )
        )
    elif len(h1) > 1:
        issues.append(
            HeadingIssue(
                level=1, text=h1[1], issue=f"{len(h1)} H1 tags found; keep one and demote the rest to H2."
            )
        )

    previous = None
    for level, text in headings:
        if previous is not None and level > previous + 1:
            issues.append(
                HeadingIssue(
                    level=level,
                    text=text,
                    issue=f"Heading jumps H{previous} to H{level}; insert an H{previous + 1} or promote this line.",
                )
            )
        previous = level

    if len(headings) < 3:
        issues.append(
            HeadingIssue(
                level=2, text="", issue="Fewer than three headings - long body text becomes hard to scan."
            )
        )
    return issues


def analyze_content(
    markdown: str,
    *,
    keyword: str = "",
    title: str = "",
    meta: str = "",
    title_target: tuple[int, int] = (50, 60),
    meta_target: tuple[int, int] = (140, 160),
) -> ContentAnalysis:
    word_count = count_words(markdown)
    ease = reading_ease(markdown)
    density = keyword_density(markdown, keyword) if keyword else 0.0
    if not keyword:
        density_note = "Add a primary keyword to measure density."
    elif density < 0.4:
        density_note = "Density is low - use the phrase in the intro, one H2 and the meta description."
    elif density > 3.0:
        density_note = "Density is high - rewrite variations instead of repeating the exact phrase."
    else:
        density_note = "Density sits in the healthy 0.4-3% range; keep the variation mix."

    return ContentAnalysis(
        word_count=word_count,
        readability=ease,
        readability_label=readability_label(ease),
        keyword_density=density,
        title_length=len(title.strip()),
        meta_length=len(meta.strip()),
        heading_issues=tuple(heading_issues(markdown)),
        density_note=density_note,
    )


def suggest_titles(keyword: str, *, year: str = "2026", count: int = 4) -> list[str]:
    kw = (keyword or "your topic").strip()
    titles = [template.format(kw=kw, year=year) for template in _TITLE_TEMPLATES]
    return titles[:count]


def suggest_meta(keyword: str, *, year: str = "2026", count: int = 2) -> list[str]:
    kw = (keyword or "your topic").strip()
    metas = [template.format(kw=kw, year=year) for template in _META_TEMPLATES]
    trimmed: list[str] = []
    for meta in metas:
        if len(meta) > 160:
            trimmed.append(textwrap.shorten(meta, width=157, placeholder="..."))
        else:
            trimmed.append(meta)
    return trimmed[:count]


def _outline_for(intent: str, primary: str, secondary: list[str]) -> list[tuple[str, str]]:
    core = [
        (f"H1: {primary}", _PURPOSES["intro"]),
        ("H2: What it is (and what it is not)", _PURPOSES["what"]),
        ("H2: Why it matters for revenue", _PURPOSES["why"]),
        ("H2: How to do it, step by step", _PURPOSES["how"]),
        ("H2: The 12-point checklist", _PURPOSES["checklist"]),
        ("H2: Cost and effort", _PURPOSES["cost"]),
        ("H2: Common mistakes", _PURPOSES["mistakes"]),
        ("H2: Proof: before and after", _PURPOSES["proof"]),
        ("H2: FAQ", _PURPOSES["faq"]),
        ("H2: Next step", _PURPOSES["cta"]),
    ]
    if intent == "transactional":
        core.insert(1, ("H2: Plans, pricing and what is included", _PURPOSES["cost"]))
        core.insert(2, ("H2: Who it is for", _PURPOSES["what"]))
    elif intent == "comparison" or intent == "commercial":
        core.insert(
            1, ("H2: Top options compared", "Compare 3-5 options in a table with criteria you can verify.")
        )
    if secondary:
        core.insert(-2, ("H2: Related questions from the keyword plan", " + ".join(secondary[:4])))
    return core


def build_brief(
    primary_keyword: str,
    *,
    secondary: list[str] | None = None,
    intent: str = "informational",
    audience: str = "marketing and product teams",
    tone: str = "practical, no hype",
    year: str = "2026",
) -> ContentBrief:
    primary = (primary_keyword or "").strip() or "your topic"
    secondary_list = [kw for kw in (secondary or []) if kw][:8]
    titles = suggest_titles(primary, year=year, count=1)
    metas = suggest_meta(primary, year=year, count=1)

    talking_points = [
        f"Answer the primary query '{primary}' in the first 60 words.",
        "Cite one benchmark number and state how it was measured.",
        f"Write for {audience}; keep sentences under 20 words and tone {tone}.",
        "Define the two terms readers confuse with the primary keyword.",
        "Include one screenshot or table that a reader could copy into a doc.",
    ]
    if secondary_list:
        talking_points.append("Work these into H2/H3 subheads: " + ", ".join(secondary_list[:5]) + ".")

    link_ideas = [
        f"Link from '{primary}' to your main service or product page with descriptive anchor text.",
        "Link out to one primary source (Google documentation, W3C spec) to back the technical claims.",
        "Add two internal links from related blog posts into this page.",
    ]

    return ContentBrief(
        primary_keyword=primary,
        secondary_keywords=tuple(secondary_list),
        search_intent=intent,
        suggested_title=titles[0],
        suggested_meta=metas[0],
        outline=tuple(_outline_for(intent, primary, secondary_list)),
        talking_points=tuple(talking_points),
        internal_link_ideas=tuple(link_ideas),
    )


def brief_to_markdown(brief: ContentBrief) -> str:
    lines = [
        f"# Content brief: {brief.primary_keyword}",
        "",
        f"- **Search intent:** {brief.search_intent}",
        f"- **Primary keyword:** {brief.primary_keyword}",
        f"- **Secondary keywords:** {', '.join(brief.secondary_keywords) or 'none'}",
        f"- **Suggested title ({len(brief.suggested_title)} chars):** {brief.suggested_title}",
        f"- **Suggested meta ({len(brief.suggested_meta)} chars):** {brief.suggested_meta}",
        "",
        "## Outline",
        "",
    ]
    for heading, purpose in brief.outline:
        lines.append(f"- **{heading}** - {purpose}")
    lines.extend(["", "## Talking points", ""])
    lines.extend(f"- {point}" for point in brief.talking_points)
    lines.extend(["", "## Internal linking", ""])
    lines.extend(f"- {idea}" for idea in brief.internal_link_ideas)
    lines.append("")
    return "\n".join(lines)
