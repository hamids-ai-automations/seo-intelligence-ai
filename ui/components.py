"""Reusable Streamlit blocks: KPI strip, score ring, finding cards, provenance.

Pages compose these instead of repeating layout code, which keeps each page file
short enough to read in one pass.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

import streamlit as st

from modules.models import AuditResult, Finding
from ui import theme

SEVERITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}


def kpi_strip(items: Sequence[tuple[str, str, str]]) -> None:
    """items: [(label, value, hint), ...] rendered as an even row of tiles."""
    if not items:
        return
    columns = st.columns(len(items), gap="small")
    for column, (label, value, hint) in zip(columns, items, strict=False):
        with column:
            st.markdown(
                f'<div class="si-kpi"><div class="label">{label}</div>'
                f'<div class="value">{value}</div><div class="hint">{hint}</div></div>',
                unsafe_allow_html=True,
            )


def score_ring(score: float, grade: str) -> None:
    color = theme.grade_color(grade)
    st.markdown(
        f'<div class="si-ring" style="--pct:{max(0, min(100, round(score)))};--ring:{color}">'
        f'<div><div><div class="score" style="color:{color}">{round(score)}</div>'
        f'<div class="grade">grade {grade}</div></div></div></div>',
        unsafe_allow_html=True,
    )


def notices(items: Iterable[str]) -> None:
    for note in items:
        st.markdown(f'<div class="si-notice">{note}</div>', unsafe_allow_html=True)


def provenance(audit: AuditResult) -> None:
    label = "Bundled sample data" if audit.source.startswith("sample") else "Live crawl"
    st.markdown(
        f'<span class="si-muted">Source: {label} ({audit.source}) - audited URL: {audit.url} - '
        f"target keyword: {audit.target_keyword or 'none set'}</span>",
        unsafe_allow_html=True,
    )


def finding_cards(findings: Sequence[Finding], *, limit: int = 12) -> None:
    if not findings:
        st.success("No failed checks in this view.", icon=":material/check_circle:")
        return
    for finding in findings[:limit]:
        color = theme.severity_color(finding.severity)
        st.markdown(
            f'<div class="si-finding" style="color:{color}">'
            f'<div class="t">{finding.title} {theme.badge(finding.severity, color)}'
            f'<span class="si-muted"> {finding.category.replace("_", " ")} - {finding.points:g} pts</span></div>'
            f'<div class="d">{finding.detail}</div>'
            f'<div class="r"><strong>Fix:</strong> {finding.recommendation}</div></div>',
            unsafe_allow_html=True,
        )
    if len(findings) > limit:
        st.caption(
            f"Showing {limit} of {len(findings)} failed checks - narrow the severity filter to see the rest."
        )


def severity_counts(audit: AuditResult) -> dict[str, int]:
    counts = dict.fromkeys(("critical", "high", "medium", "low", "info"), 0)
    counts.update({key: int(value) for key, value in audit.severity_counts().items()})
    return counts


def top_actions(audit: AuditResult, limit: int = 3) -> list[Finding]:
    """Highest-severity, highest-value failed checks - the sprint backlog."""
    return sorted(
        audit.failed_findings,
        key=lambda finding: (SEVERITY_RANK.get(finding.severity, 9), -finding.points),
    )[:limit]


def summary_block(audit: AuditResult) -> None:
    """Score ring + weighted category bars + severity mix, used by several pages."""
    from ui import charts

    left, middle, right = st.columns([1.1, 1.6, 1.1], gap="medium")
    with left:
        score_ring(audit.score, audit.grade)
        st.caption(
            f"{len(audit.failed_findings)} failed of {len(audit.findings)} checks - "
            f"{audit.facts.word_count} words on the page"
        )
    with middle:
        charts.render(
            charts.category_bars(
                [
                    {"Category": row.label, "Earned": row.earned, "Weight": row.weight}
                    for row in audit.categories
                ]
            ),
            height=250,
            alt="Earned versus available points for each of the six scoring categories",
        )
    with right:
        charts.render(
            charts.severity_donut(severity_counts(audit)),
            height=250,
            alt="Number of failed checks grouped by severity",
        )


def empty_state(message: str, hint: str = "") -> None:
    st.info(message, icon=":material/info:")
    if hint:
        st.caption(hint)


def priority_note(audit: AuditResult) -> None:
    top = top_actions(audit, 3)
    if not top:
        st.success("Nothing is blocking growth right now.", icon=":material/verified:")
        return
    st.markdown('<div class="si-section">Do these three first</div>', unsafe_allow_html=True)
    for index, finding in enumerate(top, start=1):
        color = theme.severity_color(finding.severity)
        st.markdown(
            f'<div class="si-finding" style="color:{color}"><div class="t">{index}. {finding.title}</div>'
            f'<div class="r">{finding.recommendation}</div></div>',
            unsafe_allow_html=True,
        )
