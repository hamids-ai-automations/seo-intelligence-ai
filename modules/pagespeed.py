"""PageSpeed & Core Web Vitals.

Two paths, one contract:

* ``fetch_pagespeed`` calls the PageSpeed Insights API when a key is present,
* ``estimate_pagespeed`` derives a labelled estimate from the parsed document so
  the performance category is never empty in an offline demo.

The estimate is deliberately conservative and is always tagged ``source="estimate"``
in the UI and in exported reports — it must never be mistaken for a Lighthouse run.
"""

from __future__ import annotations

from dataclasses import dataclass

import requests

from modules.config import PSI_METRICS, PSI_THRESHOLDS
from modules.models import PageFacts, PageSpeedResult

PSI_ENDPOINT = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"

# Lighthouse audit ids -> the metric names used across the app.
_AUDIT_MAP: dict[str, str] = {
    "LCP": "largest-contentful-paint",
    "CLS": "cumulative-layout-shift",
    "INP": "interaction-to-next-paint",
    "FCP": "first-contentful-paint",
    "TTFB": "server-response-time",
    "TBT": "total-blocking-time",
}


@dataclass(frozen=True, slots=True)
class PageSpeedAttempt:
    """Result of trying the API: either a payload or a human-readable reason."""

    result: PageSpeedResult | None
    error: str = ""

    @property
    def ok(self) -> bool:
        return self.result is not None


def fetch_pagespeed(
    url: str,
    *,
    api_key: str,
    strategy: str = "mobile",
    timeout: int = 45,
) -> PageSpeedAttempt:
    """Call the PageSpeed Insights API and normalise its payload."""
    if not api_key:
        return PageSpeedAttempt(None, "No PageSpeed Insights API key configured.")

    params = {
        "url": url,
        "strategy": strategy,
        "category": "performance",
        "key": api_key,
    }
    try:
        response = requests.get(PSI_ENDPOINT, params=params, timeout=timeout)
    except requests.RequestException as exc:
        return PageSpeedAttempt(None, f"{type(exc).__name__}: {exc}")

    if response.status_code != 200:
        detail = ""
        try:
            payload = response.json()
            detail = payload.get("error", {}).get("message", "")
        except ValueError:
            detail = response.text[:200]
        return PageSpeedAttempt(None, f"HTTP {response.status_code}: {detail or 'request rejected'}")

    try:
        payload = response.json()
        lighthouse = payload["lighthouseResult"]
        score = int(round(float(lighthouse["categories"]["performance"]["score"]) * 100))
        audits = lighthouse.get("audits", {})
        metrics: dict[str, float] = {}
        for name, audit_id in _AUDIT_MAP.items():
            node = audits.get(audit_id) or {}
            value = node.get("numericValue")
            if value is not None:
                metrics[name] = float(value)
    except (KeyError, TypeError, ValueError) as exc:
        return PageSpeedAttempt(None, f"Unexpected response shape: {exc}")

    if not metrics:
        return PageSpeedAttempt(None, "The API returned no numeric lab metrics for this URL.")

    return PageSpeedAttempt(
        PageSpeedResult(
            url=url,
            strategy=strategy,
            performance_score=score,
            metrics=metrics,
            source="psi",
            note="Google PageSpeed Insights (Lighthouse lab data).",
        )
    )


def estimate_pagespeed(facts: PageFacts, strategy: str = "mobile") -> PageSpeedResult:
    """Deterministic estimate derived from the document, for offline demos.

    The coefficients are a readable heuristic, not a model: markup weight and image
    count drive LCP, image count and form complexity drive CLS, document size drives
    responsiveness. It exists so the performance category has an opinion offline,
    and every surface labels it as an estimate.
    """
    kb = max(facts.html_bytes / 1024.0, 1.0)
    images = len(facts.images)
    mobile_penalty = 1.0 if strategy == "mobile" else 0.75

    lcp = (1150.0 + kb * 0.85 + images * 95.0) * mobile_penalty
    cls = min(0.02 + images * 0.012 + facts.forms * 0.015, 0.4)
    fcp = (900.0 + kb * 0.55) * mobile_penalty
    ttfb = 180.0 + kb * 0.25
    tbt = 120.0 + facts.word_count * 0.05 + images * 8.0
    inp = (140.0 + facts.forms * 60.0 + images * 4.0) * mobile_penalty

    metrics = {
        "LCP": round(lcp, 1),
        "CLS": round(cls, 3),
        "INP": round(inp, 1),
        "FCP": round(fcp, 1),
        "TTFB": round(ttfb, 1),
        "TBT": round(tbt, 1),
    }

    score = 100
    for metric, value in metrics.items():
        band = metric_band(metric, value)
        score -= {"good": 0, "needs improvement": 7, "poor": 15}[band]
    score = max(0, min(100, score))

    return PageSpeedResult(
        url=facts.final_url or facts.url,
        strategy=strategy,
        performance_score=score,
        metrics=metrics,
        source="estimate",
        note=(
            "Heuristic estimate from document weight, image count and form count. "
            "Add a PageSpeed Insights API key in Settings for measured lab data."
        ),
    )


def metric_band(metric: str, value: float) -> str:
    """Classify a metric value using the official Core Web Vitals thresholds."""
    good, poor = PSI_THRESHOLDS.get(metric, (0.0, 0.0))
    if value <= good:
        return "good"
    if value <= poor:
        return "needs improvement"
    return "poor"


def format_metric(metric: str, value: float) -> str:
    """Human formatting: seconds for large ms values, plain numbers otherwise."""
    if metric == "CLS":
        return f"{value:.3f}"
    if metric in {"LCP", "FCP", "TTFB", "TBT", "INP"}:
        if value >= 1000:
            return f"{value / 1000:.2f} s"
        return f"{value:.0f} ms"
    return f"{value:.2f}"


def metrics_table_rows(result: PageSpeedResult) -> list[dict[str, object]]:
    """Rows shaped for st.dataframe (keeps the page free of formatting logic)."""
    rows: list[dict[str, object]] = []
    for metric in PSI_METRICS:
        value = result.metrics.get(metric)
        if value is None:
            continue
        rows.append(
            {
                "metric": metric,
                "value": format_metric(metric, value),
                "band": metric_band(metric, value),
                "raw": round(float(value), 3),
            }
        )
    return rows


def opportunity_summary(result: PageSpeedResult) -> list[str]:
    """Plain-language next steps keyed off whichever metrics are in a bad band."""
    notes: list[str] = []
    for metric in PSI_METRICS:
        value = result.metrics.get(metric)
        if value is None:
            continue
        band = metric_band(metric, value)
        if band == "good":
            continue
        if metric == "LCP":
            notes.append("Preload the hero image, serve responsive sources and drop render-blocking CSS.")
        elif metric == "CLS":
            notes.append("Set explicit width/height on media and reserve space for embeds and banners.")
        elif metric in {"INP", "TBT"}:
            notes.append("Split long tasks and defer third-party scripts that are not needed at load.")
        elif metric == "FCP":
            notes.append("Inline critical CSS and cut the number of blocking font requests.")
        elif metric == "TTFB":
            notes.append("Cache HTML at the edge and reduce origin work before the first byte.")
    # De-duplicate while keeping order.
    seen: set[str] = set()
    ordered: list[str] = []
    for note in notes:
        if note not in seen:
            seen.add(note)
            ordered.append(note)
    if not ordered:
        ordered.append(
            "Core Web Vitals are all inside the good band; keep an eye on regression after releases."
        )
    return ordered


def score_series(results: list[PageSpeedResult]) -> list[tuple[str, int]]:
    """(timestamp, score) pairs for the trend chart."""
    return [(r.fetched_at, r.performance_score) for r in results if r]


def average_score(results: list[PageSpeedResult]) -> int:
    if not results:
        return 0
    return int(round(sum(r.performance_score for r in results) / len(results)))


def staleness_hint(result: PageSpeedResult) -> str:
    """Short provenance line for cards and exports."""
    stamp = result.fetched_at.replace("T", " ").replace("+00:00", " UTC")
    label = "measured by PageSpeed Insights" if is_measured(result) else "estimated offline"
    return f"{label} · {stamp}"


def is_measured(result: PageSpeedResult | None) -> bool:
    """True when the numbers came from the PageSpeed Insights API.

    ``PageSpeedResult.source`` is ``"psi"`` for API responses and ``"estimate"``
    for the offline heuristic. Callers must use this helper instead of comparing
    against their own guess at the literal, which is how the labels drifted before.
    """
    return result is not None and result.source == "psi"


def source_label(result: PageSpeedResult | None) -> str:
    """Badge text shown wherever provenance is displayed."""
    if result is None:
        return "None"
    return "API" if is_measured(result) else "Heuristic"


__all__ = [
    "PageSpeedAttempt",
    "average_score",
    "estimate_pagespeed",
    "fetch_pagespeed",
    "format_metric",
    "is_measured",
    "metric_band",
    "metrics_table_rows",
    "opportunity_summary",
    "score_series",
    "source_label",
    "staleness_hint",
]
