"""Immutable data contracts shared by every layer.

The UI renders these objects, the database serialises them, and the report
generator formats them. Keeping them frozen means a rendered audit cannot be
mutated by a page while a report is being built from the same instance.
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from datetime import UTC, datetime
from typing import Any


def utc_now_iso() -> str:
    """Single source of truth for timestamps (ISO 8601, UTC, second precision)."""
    return datetime.now(UTC).replace(microsecond=0).isoformat()


@dataclass(frozen=True, slots=True)
class Finding:
    """One check result inside a category."""

    rule_id: str
    category: str
    severity: str
    title: str
    detail: str
    recommendation: str
    points: float
    status: str = "fail"  # pass | warn | fail
    evidence: str = ""
    reference: str = ""

    @property
    def is_actionable(self) -> bool:
        return self.status in {"fail", "warn"}

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "category": self.category,
            "severity": self.severity,
            "title": self.title,
            "detail": self.detail,
            "recommendation": self.recommendation,
            "points": round(self.points, 1),
            "status": self.status,
            "evidence": self.evidence,
            "reference": self.reference,
        }


@dataclass(frozen=True, slots=True)
class CategoryScore:
    """Weighted result for one scoring category."""

    category: str
    label: str
    weight: int
    earned: float
    findings_total: int
    findings_failed: int

    @property
    def pct(self) -> float:
        return 0.0 if self.weight <= 0 else round(100.0 * self.earned / self.weight, 1)

    def to_dict(self) -> dict[str, Any]:
        return {
            "category": self.category,
            "label": self.label,
            "weight": self.weight,
            "earned": round(self.earned, 1),
            "pct": self.pct,
            "findings_total": self.findings_total,
            "findings_failed": self.findings_failed,
        }


@dataclass(frozen=True, slots=True)
class PageFacts:
    """Everything the parser could observe about one page, as plain data."""

    url: str
    final_url: str
    status_code: int
    html_bytes: int
    title: str = ""
    meta_description: str = ""
    meta_robots: str = ""
    canonical: str = ""
    lang: str = ""
    viewport: str = ""
    h1: tuple[str, ...] = ()
    headings: tuple[tuple[int, str], ...] = ()
    images: tuple[tuple[str, str], ...] = ()  # (src, alt) — alt may be ""
    links: tuple[tuple[str, str], ...] = ()  # (href, text)
    jsonld_blocks: int = 0
    forms: int = 0
    unlabeled_inputs: int = 0
    untitled_iframes: int = 0
    generic_anchor_text: int = 0
    social_tags: int = 0
    landmarks: int = 0
    word_count: int = 0
    text_html_ratio: float = 0.0
    has_https: bool = False
    body_text: str = ""  # normalised visible text, capped by the parser
    source: str = "live"  # live | sample

    @property
    def internal_links(self) -> int:
        return sum(
            1 for href, _ in self.links if href.startswith(("/", "#", "http")) and self._is_internal(href)
        )

    def _is_internal(self, href: str) -> bool:
        if href.startswith(("/", "#")):
            return True
        return href.startswith(self.url.split("//")[0] + "//" + _host(self.url))

    def to_dict(self) -> dict[str, Any]:
        return {
            "url": self.url,
            "final_url": self.final_url,
            "status_code": self.status_code,
            "html_bytes": self.html_bytes,
            "title": self.title,
            "meta_description": self.meta_description,
            "meta_robots": self.meta_robots,
            "canonical": self.canonical,
            "lang": self.lang,
            "viewport": self.viewport,
            "h1": list(self.h1),
            "headings": [[lvl, text] for lvl, text in self.headings],
            "images": [[src, alt] for src, alt in self.images],
            "links": [[href, text] for href, text in self.links],
            "jsonld_blocks": self.jsonld_blocks,
            "forms": self.forms,
            "unlabeled_inputs": self.unlabeled_inputs,
            "untitled_iframes": self.untitled_iframes,
            "generic_anchor_text": self.generic_anchor_text,
            "social_tags": self.social_tags,
            "landmarks": self.landmarks,
            "word_count": self.word_count,
            "text_html_ratio": self.text_html_ratio,
            "has_https": self.has_https,
            "body_text": self.body_text,
            "source": self.source,
        }


def _host(url: str) -> str:
    return url.split("//", 1)[-1].split("/", 1)[0].lower()


@dataclass(frozen=True, slots=True)
class PageSpeedResult:
    """Normalised PageSpeed Insights payload (or an offline estimate)."""

    url: str
    strategy: str
    performance_score: int
    metrics: dict[str, float]
    source: str = "psi"  # psi | estimate
    fetched_at: str = field(default_factory=utc_now_iso)
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "url": self.url,
            "strategy": self.strategy,
            "performance_score": self.performance_score,
            "metrics": {k: round(v, 3) for k, v in self.metrics.items()},
            "source": self.source,
            "fetched_at": self.fetched_at,
            "note": self.note,
        }


@dataclass(frozen=True, slots=True)
class AuditResult:
    """A complete audit: facts, findings, per-category scores and rollups."""

    url: str
    target_keyword: str
    grade: str
    score: int
    categories: tuple[CategoryScore, ...]
    findings: tuple[Finding, ...]
    facts: PageFacts
    pagespeed: PageSpeedResult | None = None
    created_at: str = field(default_factory=utc_now_iso)
    source: str = "live"

    @property
    def failed_findings(self) -> tuple[Finding, ...]:
        return tuple(f for f in self.findings if f.is_actionable)

    def severity_counts(self) -> dict[str, int]:
        counts = dict.fromkeys(SEVERITY_SEQUENCE, 0)
        for finding in self.failed_findings:
            counts[finding.severity] = counts.get(finding.severity, 0) + 1
        return counts

    def category_map(self) -> dict[str, CategoryScore]:
        return {c.category: c for c in self.categories}

    def to_dict(self) -> dict[str, Any]:
        return {
            "url": self.url,
            "target_keyword": self.target_keyword,
            "grade": self.grade,
            "score": self.score,
            "categories": [c.to_dict() for c in self.categories],
            "findings": [f.to_dict() for f in self.findings],
            "facts": self.facts.to_dict(),
            "pagespeed": self.pagespeed.to_dict() if self.pagespeed else None,
            "created_at": self.created_at,
            "source": self.source,
        }


SEVERITY_SEQUENCE: tuple[str, ...] = ("critical", "high", "medium", "low", "info")


@dataclass(frozen=True, slots=True)
class KeywordIdea:
    keyword: str
    intent: str
    difficulty: int
    volume_band: str
    cpc_band: str
    cluster: str
    rationale: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "keyword": self.keyword,
            "intent": self.intent,
            "difficulty": self.difficulty,
            "volume_band": self.volume_band,
            "cpc_band": self.cpc_band,
            "cluster": self.cluster,
            "rationale": self.rationale,
        }


@dataclass(frozen=True, slots=True)
class KeywordPlan:
    seed: str
    market: str
    language: str
    niche: str
    ideas: tuple[KeywordIdea, ...]
    source: str = "rules"  # rules | llm
    created_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "seed": self.seed,
            "market": self.market,
            "language": self.language,
            "niche": self.niche,
            "ideas": [i.to_dict() for i in self.ideas],
            "source": self.source,
            "created_at": self.created_at,
        }


@dataclass(frozen=True, slots=True)
class ContentBrief:
    primary_keyword: str
    secondary_keywords: tuple[str, ...]
    search_intent: str
    suggested_title: str
    suggested_meta: str
    outline: tuple[tuple[str, str], ...]  # (heading, purpose)
    talking_points: tuple[str, ...]
    internal_link_ideas: tuple[str, ...]
    source: str = "rules"
    created_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "primary_keyword": self.primary_keyword,
            "secondary_keywords": list(self.secondary_keywords),
            "search_intent": self.search_intent,
            "suggested_title": self.suggested_title,
            "suggested_meta": self.suggested_meta,
            "outline": [[h, p] for h, p in self.outline],
            "talking_points": list(self.talking_points),
            "internal_link_ideas": list(self.internal_link_ideas),
            "source": self.source,
            "created_at": self.created_at,
        }


@dataclass(frozen=True, slots=True)
class HeadingIssue:
    level: int
    text: str
    issue: str

    def to_dict(self) -> dict[str, Any]:
        return {"level": self.level, "text": self.text, "issue": self.issue}


@dataclass(frozen=True, slots=True)
class ContentAnalysis:
    word_count: int
    readability: float
    readability_label: str
    keyword_density: float
    title_length: int
    meta_length: int
    heading_issues: tuple[HeadingIssue, ...]
    density_note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "word_count": self.word_count,
            "readability": round(self.readability, 1),
            "readability_label": self.readability_label,
            "keyword_density": round(self.keyword_density, 2),
            "title_length": self.title_length,
            "meta_length": self.meta_length,
            "heading_issues": [h.to_dict() for h in self.heading_issues],
            "density_note": self.density_note,
        }


@dataclass(frozen=True, slots=True)
class CompetitorSnapshot:
    domain: str
    score: int
    grade: str
    categories: dict[str, float]
    word_count: int
    page_weight_kb: int
    lcp_ms: float
    referring_domains: int
    source: str = "sample"

    def to_dict(self) -> dict[str, Any]:
        return {
            "domain": self.domain,
            "score": self.score,
            "grade": self.grade,
            "categories": {k: round(v, 1) for k, v in self.categories.items()},
            "word_count": self.word_count,
            "page_weight_kb": self.page_weight_kb,
            "lcp_ms": round(self.lcp_ms, 1),
            "referring_domains": self.referring_domains,
            "source": self.source,
        }


@dataclass(frozen=True, slots=True)
class BacklinkProfile:
    domain: str
    referring_domains: int
    total_backlinks: int
    dofollow_ratio: float
    authority_score: int
    anchor_mix: tuple[tuple[str, float], ...]
    top_domains: tuple[tuple[str, int], ...]
    new_per_month: tuple[tuple[str, int], ...]
    source: str = "sample"

    def to_dict(self) -> dict[str, Any]:
        return {
            "domain": self.domain,
            "referring_domains": self.referring_domains,
            "total_backlinks": self.total_backlinks,
            "dofollow_ratio": round(self.dofollow_ratio, 3),
            "authority_score": self.authority_score,
            "anchor_mix": [[k, round(v, 1)] for k, v in self.anchor_mix],
            "top_domains": [[k, v] for k, v in self.top_domains],
            "new_per_month": [[k, v] for k, v in self.new_per_month],
            "source": self.source,
        }


# ---------------------------------------------------------------------------
# Rehydration
# ---------------------------------------------------------------------------


def _clean(cls, data: dict[str, Any]) -> dict[str, Any]:
    """Keep only declared dataclass fields so payloads stay forward compatible."""
    known = {field_meta.name for field_meta in fields(cls)}
    return {key: value for key, value in (data or {}).items() if key in known}


def audit_from_dict(data: dict[str, Any]) -> AuditResult:
    """Rebuild an AuditResult from a stored report payload."""
    facts_raw = _clean(PageFacts, data.get("facts") or {})
    facts_raw["h1"] = tuple(facts_raw.get("h1") or ())
    facts_raw["headings"] = tuple(tuple(item) for item in (facts_raw.get("headings") or ()))
    facts_raw["images"] = tuple(tuple(item) for item in (facts_raw.get("images") or ()))
    facts_raw["links"] = tuple(tuple(item) for item in (facts_raw.get("links") or ()))
    pagespeed_raw = data.get("pagespeed")
    pagespeed = PageSpeedResult(**_clean(PageSpeedResult, pagespeed_raw)) if pagespeed_raw else None
    return AuditResult(
        url=data.get("url", ""),
        target_keyword=data.get("target_keyword", ""),
        grade=data.get("grade", ""),
        score=int(data.get("score", 0) or 0),
        categories=tuple(
            CategoryScore(**_clean(CategoryScore, item)) for item in (data.get("categories") or ())
        ),
        findings=tuple(Finding(**_clean(Finding, item)) for item in (data.get("findings") or ())),
        facts=PageFacts(**facts_raw),
        pagespeed=pagespeed,
        created_at=data.get("created_at") or utc_now_iso(),
        source=data.get("source", "live"),
    )
