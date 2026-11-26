"""SEO Auditor: run a 100-point audit and read every rule behind the score."""

from __future__ import annotations

import streamlit as st

from modules import reporting, samples, service
from modules.config import CATEGORY_WEIGHTS
from modules.models import AuditResult
from ui import charts, components, state, theme

theme.inject()

DEFAULT_SETTINGS = state.defaults()

theme.hero(
    "SEO Auditor",
    "Technical 25 - On-page 25 - Content 20 - Performance 15 - Accessibility 10 - Crawlability 5. "
    "Every point is explained by a rule you can inspect.",
    chip="100-point rubric",
)

with st.form("auditor_run", border=True):
    row = st.columns([2, 1.4, 1])
    url = row[0].text_input("Page URL", placeholder="https://example.com/pricing")
    keyword = row[1].text_input("Target keyword", value=DEFAULT_SETTINGS.get("default_keyword", ""))
    strategy = row[2].selectbox("PageSpeed strategy", ["mobile", "desktop"], index=0)

    row2 = st.columns([1.6, 1, 1])
    labels = dict(samples.SAMPLE_LABELS)
    sample_choice = row2[0].selectbox(
        "Data source",
        ["Live crawl", *labels.values()],
        index=0,
        help="Pick a bundled sample to demo offline; the crawl path falls back to a sample automatically.",
    )
    allow_network = row2[1].toggle(
        "Allow network calls",
        value=DEFAULT_SETTINGS.get("allow_network", "true").lower() == "true",
        help="Turning this off keeps the entire run local: no fetch, no robots.txt, no PageSpeed API.",
    )
    check_pagespeed = row2[2].toggle("Include PageSpeed", value=True)
    run_clicked = st.form_submit_button("Audit this page", type="primary", icon=":material/play_arrow:")

if run_clicked:
    sample_key = (
        "" if sample_choice == "Live crawl" else next(k for k, v in labels.items() if v == sample_choice)
    )
    with st.spinner("Fetching page, evaluating rules, scoring categories…"):
        run = service.run_audit(
            url.strip(),
            keyword.strip(),
            sample_key=sample_key,
            strategy=strategy,
            allow_network=allow_network,
            check_pagespeed=check_pagespeed,
            persist=True,
        )
    state.set_active_run(run)
    st.rerun()

run = state.ensure_active_run()
audit: AuditResult = run.audit

components.summary_block(audit)
components.provenance(audit)
if run.saved_id:
    st.caption(f"Saved to local history as audit #{run.saved_id}.")
components.notices(run.notices)

st.divider()
st.markdown('<div class="si-section">Findings</div>', unsafe_allow_html=True)

filter_col, export_col = st.columns([2, 1])
severity_options = ["All", "Critical", "High", "Medium", "Low", "Info"]
severity = (
    filter_col.segmented_control(
        "Severity filter",
        severity_options,
        default="All",
        label_visibility="collapsed",
        key="auditor_severity",
    )
    or "All"
)

rows = service.findings_rows(audit, only_failed=True, severity=severity)
tabs = st.tabs(["Cards", "Table", "All rules", "Page facts"])

with tabs[0]:
    components.finding_cards(
        [f for f in audit.failed_findings if severity == "All" or f.severity == severity.lower()]
    )
with tabs[1]:
    if rows:
        st.dataframe(
            rows,
            width="stretch",
            hide_index=True,
            column_config={"Points": st.column_config.NumberColumn(format="%.1f")},
        )
    else:
        components.empty_state(
            "No failed checks match this filter.", "Switch the severity filter back to All to see the rest."
        )
with tabs[2]:
    st.dataframe(
        [
            {
                "Status": "pass" if finding.status == "pass" else "fail",
                "Severity": finding.severity,
                "Category": finding.category,
                "Check": finding.title,
                "Points": finding.points,
                "Rule": finding.rule_id,
            }
            for finding in audit.findings
        ],
        width="stretch",
        hide_index=True,
    )
    st.caption(f"{len(audit.findings)} rules evaluated across six categories.")
with tabs[3]:
    facts = audit.facts
    fact_rows = [
        ("Final URL", facts.final_url or facts.url),
        ("HTTP status", str(facts.status_code)),
        ("HTML payload", f"{facts.html_bytes / 1024:.1f} KB" if facts.html_bytes else "unknown"),
        ("Title", f"{facts.title or '(missing)'} ({len(facts.title)} chars)"),
        (
            "Meta description",
            f"{facts.meta_description or '(missing)'} ({len(facts.meta_description)} chars)",
        ),
        ("H1", f"{len(facts.h1)} heading(s): {', '.join(facts.h1) or '-'}"),
        ("Canonical", facts.canonical or "(not set)"),
        ("Meta robots", facts.meta_robots or "(not set)"),
        ("Language / viewport", f"{facts.lang or '(missing)'} / {facts.viewport or '(missing)'}"),
        (
            "Images",
            f"{len(facts.images)} total, "
            f"{sum(1 for _src, alt in facts.images if not alt)} without alt",
        ),
        ("Links", f"{len(facts.links)} total"),
        ("Word count", f"{facts.word_count} words ({facts.text_html_ratio:.1%} text-to-HTML ratio)"),
    ]
    st.dataframe(
        [{"Attribute": key, "Value": value} for key, value in fact_rows], width="stretch", hide_index=True
    )

st.divider()
left, right = st.columns([1, 1], gap="large")
with left:
    st.markdown('<div class="si-section">How the 100 points are weighted</div>', unsafe_allow_html=True)
    st.dataframe(
        [
            {"Category": key.replace("_", " ").title(), "Max points": value}
            for key, value in CATEGORY_WEIGHTS.items()
        ],
        width="stretch",
        hide_index=True,
    )
    st.caption(
        "Grades: A >= 90, B >= 80, C >= 70, D >= 60, F below 60. "
        "Category scores are the sum of earned rule points, capped at the category weight."
    )
with right:
    st.markdown('<div class="si-section">Download this audit</div>', unsafe_allow_html=True)
    st.download_button(
        "JSON",
        data=reporting.to_json_bytes(audit),
        file_name=reporting.safe_filename(audit.url, "json"),
        mime="application/json",
        icon=":material/data_object:",
        width="stretch",
    )
    st.download_button(
        "CSV (findings)",
        data=reporting.to_csv_bytes(audit),
        file_name=reporting.safe_filename(audit.url, "csv"),
        mime="text/csv",
        icon=":material/table_view:",
        width="stretch",
    )
    if st.button("Open reports page", icon=":material/description:", width="stretch"):
        st.switch_page("app_pages/reports.py")

with st.expander("Category detail", icon=":material/analytics:"):
    charts.render(
        charts.category_bars(
            [{"Category": row.label, "Earned": row.earned, "Weight": row.weight} for row in audit.categories]
        ),
        height=250,
        alt="Bar chart comparing earned points with the maximum available per category",
    )
    st.dataframe(service.category_rows(audit), width="stretch", hide_index=True)
