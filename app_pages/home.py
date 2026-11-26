"""Overview: the current score, what to fix next, and a way to audit a new URL."""

from __future__ import annotations

import streamlit as st

from database import db
from modules import samples, service
from ui import charts, components, state, theme

theme.inject()

run = state.ensure_active_run()
audit = run.audit

theme.hero(
    "Overview",
    "One score, six weighted categories, and a short list of fixes ranked by severity and points.",
    chip=f"active audit - {audit.source}",
)

components.kpi_strip(
    [
        ("Score", f"{round(audit.score)} / 100", f"grade {audit.grade}"),
        ("Failed checks", str(len(audit.failed_findings)), f"of {len(audit.findings)} rules evaluated"),
        ("Critical", str(components.severity_counts(audit).get("critical", 0)), "fix before anything else"),
        ("Target keyword", audit.target_keyword or "not set", "sets the content-score baseline"),
    ]
)

st.write("")
components.summary_block(audit)

left, right = st.columns([1.25, 1], gap="large")
with left:
    st.markdown('<div class="si-section">Priority queue</div>', unsafe_allow_html=True)
    components.priority_note(audit)
with right:
    st.markdown('<div class="si-section">Audit provenance</div>', unsafe_allow_html=True)
    components.provenance(audit)
    components.notices(run.notices[:2])
    if st.button("Open the full report", icon=":material/fact_check:", width="stretch"):
        st.switch_page("app_pages/auditor.py")

st.divider()
st.markdown('<div class="si-section">Audit a new page</div>', unsafe_allow_html=True)

with st.form("quick_audit", border=True):
    url_col, keyword_col = st.columns([2, 1.2])
    url = url_col.text_input("Page URL", value="", placeholder="https://example.com")
    keyword = keyword_col.text_input("Target keyword", value=state.defaults().get("default_keyword", ""))
    sample_labels = dict(samples.SAMPLE_LABELS)
    sample_choice = st.selectbox(
        "…or score a bundled sample instead of crawling",
        options=["Live crawl"] + list(sample_labels.values()),
        index=0,
        help="Samples make the app fully demonstrable offline. The crawl path degrades to a sample if the fetch fails.",
    )
    submitted = st.form_submit_button("Run audit", type="primary", icon=":material/play_arrow:")

if submitted:
    sample_key = ""
    if sample_choice != "Live crawl":
        sample_key = next(key for key, label in sample_labels.items() if label == sample_choice)
    with st.spinner("Fetching, scoring and saving…"):
        new_run = service.run_audit(
            url.strip(),
            keyword.strip(),
            sample_key=sample_key,
            strategy=state.defaults().get("pagespeed_strategy", "mobile"),
            allow_network=state.network_allowed(),
            persist=True,
        )
    state.set_active_run(new_run)
    st.rerun()

history = []
try:
    history = list(reversed(db.score_history(limit=20)))
except Exception:  # noqa: BLE001 - history is optional
    history = []

if history:
    st.divider()
    st.markdown('<div class="si-section">Score trend across stored audits</div>', unsafe_allow_html=True)
    charts.render(
        charts.history_line(history),
        height=240,
        alt="Line chart of stored audit scores over time",
    )
    st.caption(f"{len(history)} stored audits in the local SQLite history (oldest to newest).")

recent = []
try:
    recent = db.list_audits(limit=8)
except Exception:  # noqa: BLE001
    recent = []

if recent:
    with st.expander("Recent audits", icon=":material/history:", expanded=False):
        st.dataframe(
            [
                {
                    "Saved": str(row.get("created_at", ""))[:16],
                    "URL": row.get("url", ""),
                    "Score": row.get("score", 0),
                    "Grade": row.get("grade", ""),
                    "Source": row.get("source", ""),
                }
                for row in recent
            ],
            width="stretch",
            hide_index=True,
        )
