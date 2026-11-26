"""Audit orchestration: the one place pages call to turn a URL into an audit.

Pages stay declarative. Everything that touches the network, the samples and the
database lives here, and every degradation is recorded in ``notices`` so the UI can
tell the truth about what happened instead of silently showing sample numbers.
"""

from __future__ import annotations

import dataclasses
import re
from dataclasses import dataclass
from urllib.parse import urlparse

from modules import (
    auditor,
    backlinks,
    competitors,
    content,
    fetcher,
    keywords,
    pagespeed,
    parser,
    reporting,
    samples,
)
from modules.llm import PSI_KEY_ENV, resolve_secret
from modules.models import AuditResult, PageFacts

FALLBACK_SAMPLE = "novastore"


@dataclass(frozen=True, slots=True)
class AuditRun:
    """An audit plus the provenance a reviewer needs to trust it."""

    audit: AuditResult
    notices: tuple[str, ...] = ()
    robots_status: str = "unknown"
    robots_text: str = ""
    sitemap_available: bool = False
    pagespeed_api_used: bool = False
    saved_id: int | None = None

    @property
    def is_sample(self) -> bool:
        return self.audit.source.startswith("sample")

    def notice_block(self) -> str:
        return "\n".join(f"- {note}" for note in self.notices)


def _robots_allows(robots_text: str, url: str) -> bool:
    """Minimal robots.txt matcher: honours the * group and Disallow prefixes."""
    path = urlparse(url).path or "/"
    applies = False
    for raw_line in (robots_text or "").splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        field, _, value = line.partition(":")
        field = field.strip().lower()
        value = value.strip()
        if field == "user-agent":
            applies = value == "*"
        elif field == "disallow" and applies and value and path.startswith(value):
            return False
    return True


def _facts_from_sample(sample_key: str, target_url: str = "") -> PageFacts:
    site = samples.get_sample(sample_key)
    url = target_url or site["url"]
    return parser.parse_html(
        site["html"],
        url=url,
        final_url=url,
        status_code=200,
        html_bytes=len(site["html"].encode("utf-8")),
        source=f"sample:{sample_key}",
    )


def run_audit(
    url: str,
    target_keyword: str = "",
    *,
    sample_key: str = "",
    strategy: str = "mobile",
    allow_network: bool = True,
    check_pagespeed: bool = True,
    persist: bool = True,
) -> AuditRun:
    """Fetch, parse, score and (optionally) persist one URL.

    Never raises for network reasons: a failed fetch falls back to the bundled
    weak sample with an explicit notice, so the rest of the app stays explorable.
    """
    notices: list[str] = []
    keyword = (target_keyword or "").strip()
    robots_text = ""
    robots_status = "unknown"
    robots_note = ""
    sitemap_available = False
    sitemap_note = ""
    pagespeed_api_used = False

    if sample_key:
        site = samples.get_sample(sample_key)
        facts = _facts_from_sample(sample_key, url or site["url"])
        robots_text = site["robots_txt"]
        source_label = f"sample:{sample_key}"
        notices.append(f"Loaded the bundled sample '{site['label']}' - no live request was made.")
        robots_status = "allowed" if _robots_allows(robots_text, site["url"]) else "blocked"
        robots_note = "Sample robots.txt was evaluated locally."
        sitemap_available = bool(site["sitemap_xml"])
        sitemap_note = "Sample sitemap is populated." if sitemap_available else "Sample sitemap is empty."
        page = None
    else:
        page = None
        try:
            page = fetcher.fetch(url, timeout=20)
        except fetcher.UnsafeURLError as exc:
            notices.append(f"URL rejected ({exc}). Showing the {FALLBACK_SAMPLE} sample instead.")
        except Exception as exc:  # noqa: BLE001 - any transport error is a fallback trigger
            notices.append(
                f"Fetch failed ({exc.__class__.__name__}). Showing the {FALLBACK_SAMPLE} sample instead."
            )

        if page is not None and page.ok:
            facts = parser.parse_html(
                page.text,
                url=page.url,
                final_url=page.final_url,
                status_code=page.status_code,
                html_bytes=page.html_bytes or len(page.text.encode("utf-8")),
                source="live",
            )
            source_label = "live"
            notices.append(f"Live fetch succeeded (HTTP {page.status_code}, {page.elapsed_ms} ms).")
        else:
            if page is not None:
                notices.append(
                    f"Live fetch returned '{page.reason}'. Showing the {FALLBACK_SAMPLE} sample instead."
                )
            facts = _facts_from_sample(FALLBACK_SAMPLE, url)
            source_label = f"sample:{FALLBACK_SAMPLE}"
            page = None

        if not allow_network:
            notices.append(
                "Network access is disabled in Settings: robots.txt and sitemap.xml were not checked."
            )
        elif page is not None:
            try:
                robots = fetcher.fetch_robots(url)
                robots_text = robots.text if robots.ok else ""
                if robots.ok:
                    if _robots_allows(robots_text, url):
                        robots_status = "allowed"
                        robots_note = "robots.txt allows the audited path."
                    else:
                        robots_status = "blocked"
                        robots_note = (
                            "robots.txt disallows the audited path for the matching user-agent group."
                        )
                elif robots.status_code in {404, 410}:
                    robots_status = "missing"
                    robots_note = f"No robots.txt published (HTTP {robots.status_code})."
                else:
                    robots_note = f"robots.txt returned HTTP {robots.status_code}; crawl rules unknown."

                sitemap = fetcher.fetch_sitemap(url)
                sitemap_available = sitemap.ok and "<urlset" in sitemap.text.lower()
                if sitemap_available:
                    sitemap_note = "sitemap.xml is reachable and contains a <urlset>."
                elif fetcher.sitemap_declared(robots_text):
                    sitemap_note = "robots.txt declares a sitemap but /sitemap.xml returned no usable urlset."
                else:
                    sitemap_note = "No sitemap found at /sitemap.xml and none declared in robots.txt."
            except Exception as exc:  # noqa: BLE001 - never fail the audit over an optional probe
                robots_note = f"robots/sitemap probe failed: {exc.__class__.__name__}."
                notices.append(robots_note)

    # PageSpeed: real API when a key exists and the run is live, heuristic otherwise.
    psi_result = None
    if check_pagespeed:
        api_key, _ = resolve_secret(PSI_KEY_ENV)
        if api_key and allow_network and not sample_key and facts.final_url:
            attempt = pagespeed.fetch_pagespeed(facts.final_url, api_key=api_key, strategy=strategy)
            if attempt.ok and attempt.result is not None:
                psi_result = attempt.result
                pagespeed_api_used = True
                notices.append("PageSpeed Insights API returned live measurements.")
            else:
                psi_result = pagespeed.estimate_pagespeed(facts, strategy)
                notices.append(
                    f"PageSpeed API unavailable ({attempt.error or 'no result'}); using the offline heuristic estimate."
                )
        else:
            psi_result = pagespeed.estimate_pagespeed(facts, strategy)
            notices.append(
                "PageSpeed is an offline heuristic estimate (no PAGESPEED_API_KEY, sample run, or network disabled)."
            )
    else:
        notices.append(
            "PageSpeed check was skipped, so the performance metrics are unmeasured and the "
            "score is scaled over the remaining points."
        )

    context = auditor.AuditContext(
        target_keyword=keyword,
        robots_status=robots_status,
        robots_note=robots_note,
        sitemap_available=sitemap_available,
        sitemap_note=sitemap_note,
        pagespeed=psi_result,
    )
    audit = auditor.build_audit(facts, target_keyword=keyword, context=context, pagespeed=psi_result)
    audit = dataclasses.replace(audit, source=source_label)

    saved_id = None
    if persist:
        try:
            from database import db

            db.init_db()
            saved_id = db.save_audit(
                reporting.build_payload(audit),
                url=audit.url,
                final_url=facts.final_url,
                target_keyword=keyword,
                score=audit.score,
                grade=audit.grade,
                source=source_label,
            )
        except Exception as exc:  # noqa: BLE001 - persistence must never break a render
            notices.append(f"Audit could not be saved to SQLite ({exc.__class__.__name__}).")

    return AuditRun(
        audit=audit,
        notices=tuple(notices),
        robots_status=robots_status,
        robots_text=robots_text,
        sitemap_available=sitemap_available,
        pagespeed_api_used=pagespeed_api_used,
        saved_id=saved_id,
    )


def findings_rows(
    audit: AuditResult, *, only_failed: bool = True, severity: str = ""
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for finding in audit.findings:
        if only_failed and not finding.is_actionable:
            continue
        if severity and severity != "All" and finding.severity != severity.lower():
            continue
        rows.append(
            {
                "Severity": finding.severity,
                "Category": finding.category.replace("_", " ").title(),
                "Check": finding.title,
                "Points": finding.points,
                "What to do": finding.recommendation,
                "Rule": finding.rule_id,
            }
        )
    return rows


def category_rows(audit: AuditResult) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for row in audit.categories:
        rows.append(
            {
                "Category": row.label,
                "Earned": row.earned,
                "Weight": row.weight,
                "Percent": round(row.earned / row.weight * 100) if row.weight else 0,
                "Failed checks": row.findings_failed,
            }
        )
    return rows


def keyword_dashboard(
    seed: str, *, market: str = "United States", language: str = "English", niche: str = "", limit: int = 40
):
    return keywords.build_plan(seed, market=market, language=language, niche=niche, limit=limit)


def content_analysis(markdown: str, keyword: str, *, title: str = "", meta: str = ""):
    """Analyse pasted draft text and derive a content brief from it."""
    analysis = content.analyze_content(markdown, keyword=keyword, title=title, meta=meta)
    brief = content.build_brief(keyword)
    return analysis, brief


def competitor_landscape(domains: list[str], *, allow_network: bool = False):
    """Returns (snapshots, notices); every snapshot is labelled live or modelled."""
    return competitors.analyze_many(
        [domain for domain in domains if domain.strip()], allow_network=allow_network
    )


def backlink_profile(domain: str):
    return backlinks.build_profile(domain)


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
