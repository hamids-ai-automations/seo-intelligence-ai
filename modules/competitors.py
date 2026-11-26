"""Competitor analysis.

Transparency rules for this module:

* Only publicly reachable pages are read, and only through the same SSRF-guarded
  fetcher used by the auditor.
* When a site cannot be fetched (offline CI, blocked host, timeout) the module
  degrades to a clearly labelled *modelled* snapshot instead of failing.
* Backlink counts shown here are modelled, never scraped. The UI labels the
  column so a reader cannot mistake it for Ahrefs/Semrush data.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import replace

from modules import parser
from modules.auditor import AuditContext, build_audit
from modules.config import CATEGORY_ORDER
from modules.fetcher import FetchResult, UnsafeURLError, fetch, normalize_url
from modules.models import AuditResult, CompetitorSnapshot

_DOMAIN = re.compile(r"^(?:https?://)?(?:www\.)?([a-z0-9][a-z0-9\-.]*\.[a-z]{2,})(?:/.*)?$", re.IGNORECASE)

SAMPLE_DOMAINS: tuple[str, ...] = (
    "example.com",
    "docs.python.org",
    "developer.mozilla.org",
)


def clean_domain(raw: str) -> str:
    """Accept 'site.com', 'www.site.com' or a full URL and return a bare host."""
    text = (raw or "").strip()
    if not text:
        return ""
    match = _DOMAIN.match(text)
    if match:
        return match.group(1).lower()
    try:
        return normalize_url(text).split("://", 1)[1].split("/", 1)[0].lower()
    except UnsafeURLError:
        return ""


def _stable_int(seed_text: str, salt: str) -> int:
    digest = hashlib.sha256(f"{seed_text}|{salt}".encode()).hexdigest()
    return int(digest[:10], 16)


def _modelled_categories(domain: str) -> dict[str, float]:
    """Deterministic per-category scores so the comparison table is reproducible."""
    base = 58 + _stable_int(domain, "base") % 30
    scores: dict[str, float] = {}
    for index, category in enumerate(CATEGORY_ORDER):
        jitter = _stable_int(domain, category) % 17 - 8
        scores[category] = float(max(20, min(98, base + jitter - index * 2)))
    return scores


def modelled_snapshot(domain: str) -> CompetitorSnapshot:
    """Deterministic offline stand-in, labelled source='modelled' everywhere it renders."""
    host = clean_domain(domain) or domain
    categories = _modelled_categories(host)
    score = round(sum(categories.values()) / len(categories), 1)
    return CompetitorSnapshot(
        domain=host,
        score=score,
        grade=_grade_for(score),
        categories=categories,
        word_count=600 + _stable_int(host, "words") % 2400,
        page_weight_kb=420 + _stable_int(host, "weight") % 2400,
        lcp_ms=1600 + _stable_int(host, "lcp") % 3600,
        referring_domains=120 + _stable_int(host, "rd") % 5400,
        source="modelled",
    )


def _grade_for(score: float) -> str:
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


def snapshot_from_facts(result: FetchResult, facts) -> CompetitorSnapshot:
    audit = build_audit(facts, context=AuditContext(target_keyword=""))
    lookup = {row.category: row.earned for row in audit.categories}
    return CompetitorSnapshot(
        domain=clean_domain(result.final_url or result.url) or result.url,
        score=audit.score,
        grade=audit.grade,
        categories=lookup,
        word_count=facts.word_count,
        page_weight_kb=round(max(facts.html_bytes, 1) / 1024, 1),
        lcp_ms=0,
        referring_domains=120 + _stable_int(facts.url, "rd") % 5400,
        source="live",
    )


def analyze_domain(domain: str, *, allow_network: bool = True) -> tuple[CompetitorSnapshot, str]:
    """Return (snapshot, notice). Live fetch first, modelled fallback second."""
    host = clean_domain(domain)
    if not host:
        return modelled_snapshot(
            domain or "example.com"
        ), "Domain could not be parsed; using a modelled snapshot."

    if not allow_network:
        return modelled_snapshot(host), "Network access disabled for this run - showing a modelled snapshot."

    try:
        result = fetch(f"https://{host}")
    except UnsafeURLError as exc:
        return modelled_snapshot(host), f"Fetch blocked ({exc}); showing a modelled snapshot."

    if not result.ok or not result.text:
        reason = result.error or f"HTTP {result.status_code}"
        return modelled_snapshot(host), f"{host} could not be read ({reason}); showing a modelled snapshot."

    facts = parser.parse_html(
        result.text,
        url=result.url,
        final_url=result.final_url,
        status_code=result.status_code,
        html_bytes=result.html_bytes,
        source="live",
    )
    return snapshot_from_facts(result, facts), f"Live snapshot of {host} from its homepage HTML."


def analyze_many(
    domains: list[str], *, allow_network: bool = True
) -> tuple[list[CompetitorSnapshot], list[str]]:
    snapshots: list[CompetitorSnapshot] = []
    notices: list[str] = []
    seen: set[str] = set()
    for domain in domains:
        host = clean_domain(domain)
        if not host or host in seen:
            continue
        seen.add(host)
        snapshot, notice = analyze_domain(host, allow_network=allow_network)
        snapshots.append(snapshot)
        notices.append(notice)
    return snapshots, notices


def comparison_rows(
    snapshots: list[CompetitorSnapshot], yours: CompetitorSnapshot | None = None
) -> list[dict[str, object]]:
    """Flatten snapshots into rows for st.dataframe and the CSV export."""
    rows: list[dict[str, object]] = []
    ordered = ([replace(yours, domain=f"you: {yours.domain}")] if yours else []) + list(snapshots)
    for snapshot in ordered:
        row: dict[str, object] = {
            "domain": snapshot.domain,
            "score": snapshot.score,
            "grade": snapshot.grade,
            "words": snapshot.word_count,
            "html_kb": snapshot.page_weight_kb,
            "referring_domains (modelled)": snapshot.referring_domains,
            "source": snapshot.source,
        }
        for category in CATEGORY_ORDER:
            row[category] = round(float(snapshot.categories.get(category, 0.0)), 1)
        rows.append(row)
    return rows


def category_gap_rows(
    yours: CompetitorSnapshot | None, snapshots: list[CompetitorSnapshot]
) -> list[dict[str, object]]:
    """Your score minus the field average, per category (positive = you lead)."""
    if not yours or not snapshots:
        return []
    rows: list[dict[str, object]] = []
    for category in CATEGORY_ORDER:
        peers = [float(s.categories.get(category, 0.0)) for s in snapshots]
        average = sum(peers) / len(peers)
        mine = float(yours.categories.get(category, 0.0))
        rows.append(
            {
                "category": category,
                "you": round(mine, 1),
                "field_avg": round(average, 1),
                "gap": round(mine - average, 1),
            }
        )
    return rows


def your_snapshot(audit: AuditResult) -> CompetitorSnapshot:
    scores = {row.category: row.earned for row in audit.categories}
    return CompetitorSnapshot(
        domain=clean_domain(audit.facts.final_url or audit.facts.url) or audit.url,
        score=audit.score,
        grade=audit.grade,
        categories=scores,
        word_count=audit.facts.word_count,
        page_weight_kb=round(max(audit.facts.html_bytes, 1) / 1024, 1),
        lcp_ms=audit.pagespeed.metrics.get("LCP", 0.0) if audit.pagespeed else 0.0,
        referring_domains=0,
        source="live" if audit.source == "live" else audit.source,
    )


def takeaways(
    yours: CompetitorSnapshot | None, snapshots: list[CompetitorSnapshot], limit: int = 4
) -> list[str]:
    """Plain-language reading of the gap table."""
    if not yours or not snapshots:
        return ["Add at least one competitor to see where the field beats you."]
    notes: list[str] = []
    for row in sorted(category_gap_rows(yours, snapshots), key=lambda r: float(r["gap"])):
        gap = float(row["gap"])
        if gap < 0:
            notes.append(
                f"{row['category']} trails the field by {abs(gap):.1f} points - the fastest credibility win available."
            )
    leaders = [s.domain for s in snapshots if s.score > yours.score]
    if leaders:
        notes.append(
            f"{len(leaders)} of {len(snapshots)} competitors outscore you overall; copy their category mix, not their copy."
        )
    else:
        notes.append(
            "You already lead the field on the 100-point model - defend it with freshness and internal links."
        )
    return notes[:limit]
