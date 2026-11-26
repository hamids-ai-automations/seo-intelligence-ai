"""Competitor Analysis: score public competitor pages and compare them with your audit."""

from __future__ import annotations

import dataclasses

import streamlit as st

from database import db
from modules import competitors, service
from ui import charts, components, state, theme

theme.inject()

theme.hero(
    "Competitor Analysis",
    "Score any public page on the same 100-point rubric used for your own audit, then read the "
    "gap per category instead of a single vanity number.",
    chip="public pages only",
)

run = state.ensure_active_run()
mine = competitors.your_snapshot(run.audit)

with st.form("competitor_form", border=True):
    left, right = st.columns([2.2, 1])
    raw = left.text_area(
        "Competitor domains or URLs (one per line)",
        value="",
        height=110,
        placeholder="example-competitor.com\nhttps://another-competitor.com",
    )
    allow_network = right.toggle(
        "Allow live fetch",
        value=state.network_allowed(),
        help="Off: deterministic modelled snapshots, identical every run. On: fetch and score the real page.",
    )
    compare = right.form_submit_button("Compare", type="primary", icon=":material/compare_arrows:")

if compare:
    domains = [line.strip() for line in raw.splitlines() if line.strip()]
    if not domains:
        st.warning("Add at least one domain to compare.", icon=":material/warning:")
    else:
        with st.spinner("Scoring competitors…"):
            snapshots, notices = service.competitor_landscape(domains, allow_network=allow_network)
        for snapshot in snapshots:
            payload = dataclasses.asdict(snapshot)
            payload["categories"] = dict(snapshot.categories)
            db.save_competitor_snapshot(
                payload,
                domain=snapshot.domain,
                score=snapshot.score,
                source=snapshot.source,
            )
        st.session_state["competitor_snapshots"] = snapshots
        st.session_state["competitor_notices"] = notices
        st.rerun()

snapshots = st.session_state.get("competitor_snapshots")
notices = st.session_state.get("competitor_notices", [])

if not snapshots:
    components.kpi_strip(
        [
            ("Your score", f"{mine.score}", f"grade {mine.grade}"),
            ("Competitors", "0", "add domains above"),
            ("Rubric", "100 pts", "same weights as your audit"),
        ]
    )
    components.empty_state(
        "No competitors scored yet.",
        "Enter one or more public domains. Leave live fetch off to work fully offline.",
    )
else:
    components.notices(notices)
    field_avg = sum(snapshot.score for snapshot in snapshots) / len(snapshots)
    leader = max(snapshots, key=lambda snapshot: snapshot.score)
    components.kpi_strip(
        [
            ("Your score", f"{mine.score}", f"grade {mine.grade}"),
            ("Field average", f"{field_avg:.1f}", f"{len(snapshots)} competitors"),
            ("Leader", leader.domain, f"score {leader.score}"),
            ("Your gap to leader", f"{mine.score - leader.score:+.1f}", "positive means you lead"),
        ]
    )

    st.divider()
    left, right = st.columns([1, 1.15], gap="large")
    with left:
        st.markdown('<div class="si-section">Category profile</div>', unsafe_allow_html=True)
        rivals = {snapshot.domain: dict(snapshot.categories) for snapshot in snapshots[:3]}
        charts.render(
            charts.competitor_radar(dict(mine.categories), rivals),
            height=340,
            alt="Radar chart comparing your category scores with up to four competitors",
        )
    with right:
        st.markdown('<div class="si-section">Gap to the field average</div>', unsafe_allow_html=True)
        st.dataframe(
            [
                {
                    "Category": row["category"].replace("_", " ").title(),
                    "You": row["you"],
                    "Field avg": row["field_avg"],
                    "Gap": row["gap"],
                }
                for row in competitors.category_gap_rows(mine, snapshots)
            ],
            width="stretch",
            hide_index=True,
            column_config={"Gap": st.column_config.NumberColumn(format="%+.1f")},
        )
        st.caption("Category scores are normalised to 100 so different weights stay comparable.")

    st.markdown('<div class="si-section">Side-by-side</div>', unsafe_allow_html=True)
    st.dataframe(competitors.comparison_rows(snapshots, yours=mine), width="stretch", hide_index=True)

    st.markdown('<div class="si-section">What to take from this</div>', unsafe_allow_html=True)
    for item in competitors.takeaways(mine, snapshots):
        st.markdown(f"- {item}")

    with st.expander("Provenance for each competitor", icon=":material/fact_check:"):
        st.dataframe(
            [
                {
                    "Domain": snapshot.domain,
                    "Source": snapshot.source,
                    "Words": snapshot.word_count,
                    "Page weight (KB)": snapshot.page_weight_kb,
                    "LCP (ms)": snapshot.lcp_ms if snapshot.lcp_ms is not None else "-",
                    "Referring domains": snapshot.referring_domains,
                }
                for snapshot in snapshots
            ],
            width="stretch",
            hide_index=True,
        )
        st.caption(
            "Rows with source 'modelled' are deterministic estimates derived from the domain string, "
            "not measurements. Rows with source 'live' or 'sample:*' come from real parsed HTML."
        )

st.divider()
st.markdown('<div class="si-section">Saved snapshots</div>', unsafe_allow_html=True)
try:
    stored = db.list_competitor_snapshots(limit=15)
except Exception:  # noqa: BLE001
    stored = []
if stored:
    st.dataframe(stored, width="stretch", hide_index=True)
else:
    components.empty_state(
        "No snapshots stored yet.", "Comparisons are saved automatically once you run one."
    )
