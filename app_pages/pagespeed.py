"""PageSpeed & Performance: Core Web Vitals with honest provenance.

Live numbers require a PageSpeed Insights API key. Without one the page shows the
offline heuristic and says so on every surface that displays a metric.
"""

from __future__ import annotations

import streamlit as st

from modules import pagespeed, service
from modules.llm import PSI_KEY_ENV, resolve_secret
from ui import components, state, theme

theme.inject()

theme.hero(
    "PageSpeed & Performance",
    "Core Web Vitals for the active audit, the thresholds each metric is judged against, "
    "and the fixes that move lab scores fastest.",
    chip="PageSpeed Insights",
)

run = state.ensure_active_run()
result = run.audit.pagespeed
key_present = bool(resolve_secret(PSI_KEY_ENV)[0])

top_left, top_right = st.columns([1.4, 1.6], gap="large")
with top_left:
    components.kpi_strip(
        [
            ("Performance", f"{result.performance_score if result else 0}", "lab score out of 100"),
            ("Strategy", result.strategy if result else "-", "mobile emulation is the stricter test"),
            (
                "Data source",
                pagespeed.source_label(result),
                "API = measured by PageSpeed Insights, Heuristic = offline estimate",
            ),
        ]
    )
    if result and result.note:
        st.caption(result.note)
    st.caption(pagespeed.staleness_hint(result) if result else "No PageSpeed result for this audit.")
    if not key_present:
        st.info(
            "No PAGESPEED_API_KEY found, so scores come from the offline heuristic model. "
            "Add the key in Settings & Integrations for measured lab data.",
            icon=":material/info:",
        )

with top_right:
    if result:
        st.markdown('<div class="si-section">Metric bands</div>', unsafe_allow_html=True)
        st.dataframe(
            [
                {
                    "Metric": row["metric"],
                    "Value": row["value"],
                    "Band": row["band"],
                    "Good below": pagespeed.format_metric(
                        row["metric"], pagespeed.PSI_THRESHOLDS[row["metric"]][0]
                    ),
                }
                for row in pagespeed.metrics_table_rows(result)
            ],
            width="stretch",
            hide_index=True,
        )

st.divider()
if result:
    left, right = st.columns([1, 1], gap="large")
    with left:
        st.markdown('<div class="si-section">What to fix, in order</div>', unsafe_allow_html=True)
        for item in pagespeed.opportunity_summary(result):
            st.markdown(f"- {item}")
    with right:
        st.markdown('<div class="si-section">Re-measure</div>', unsafe_allow_html=True)
        strategy = st.segmented_control(
            "Strategy", ["mobile", "desktop"], default=result.strategy, key="psi_strategy"
        )
        st.caption(
            "A re-measure fetches the live URL again. Without an API key the app re-runs the "
            "heuristic on freshly parsed HTML."
        )
        if st.button("Re-measure performance", icon=":material/refresh:", width="stretch"):
            with st.spinner("Measuring…"):
                refreshed = service.run_audit(
                    run.audit.facts.final_url or run.audit.url,
                    run.audit.target_keyword,
                    strategy=strategy or "mobile",
                    allow_network=state.network_allowed(),
                    check_pagespeed=True,
                    persist=False,
                )
            state.set_active_run(refreshed)
            st.rerun()
else:
    components.empty_state(
        "This audit was run with PageSpeed disabled.",
        "Enable 'Include PageSpeed' on the SEO Auditor page and run the audit again.",
    )

st.divider()
st.markdown('<div class="si-section">Performance-related findings</div>', unsafe_allow_html=True)
performance_findings = [f for f in run.audit.failed_findings if f.category == "performance"]
if performance_findings:
    components.finding_cards(performance_findings)
else:
    st.success("No failed performance checks for this page.", icon=":material/check_circle:")

with st.expander("How the offline estimate works", icon=":material/science:"):
    st.markdown(
        "The estimator is deterministic and documented, not a hidden guess. It derives LCP, CLS, INP, "
        "FCP, TTFB and TBT from three observable page facts: HTML payload size, image count and the "
        "presence of forms. Each metric then maps to the same Core Web Vitals thresholds Google publishes, "
        "so the bands stay meaningful even when the numbers are modelled. Run with an API key to replace "
        "estimates with measured lab data; the UI labels which one you are looking at."
    )
