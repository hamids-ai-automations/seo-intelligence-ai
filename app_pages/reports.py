"""Reports: rebuild any stored audit into PDF, CSV and JSON, then export or persist."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from database import db
from modules import models, reporting
from ui import components, state, theme

theme.inject()

theme.hero(
    "Reports",
    "Every audit is replayable. Pick a stored run, rebuild the exact payload, and export it as PDF "
    "for stakeholders, CSV for spreadsheets, or JSON for automation.",
    chip="PDF / CSV / JSON",
)

run = state.ensure_active_run()
active = run.audit

history = db.list_audits(limit=40)
options: dict[str, int | None] = {"Active audit (current session)": None}
for row in history:
    label = f"#{row['id']} - {row['url']} - {row['score']} ({row['grade']}) - {row['created_at'][:16]}"
    options[label] = int(row["id"])

choice = st.selectbox("Audit to export", list(options), index=0)

if options[choice] is None:
    audit = active
else:
    stored = db.get_audit(options[choice])
    if stored is None:
        st.error("That audit is no longer stored.", icon=":material/error:")
        st.stop()
    try:
        audit = models.audit_from_dict(stored["payload_data"])
    except Exception as exc:  # noqa: BLE001
        st.error(f"Stored payload could not be rebuilt: {exc}", icon=":material/error:")
        st.stop()

counts = audit.severity_counts()
components.kpi_strip(
    [
        ("Score", f"{audit.score}", f"grade {audit.grade}"),
        ("Critical", f"{counts.get('critical', 0)}", f"{len(audit.failed_findings)} findings total"),
        ("High", f"{counts.get('high', 0)}", "fix this sprint"),
        ("Source", audit.source, f"audited {audit.created_at[:16]}"),
    ]
)

st.caption(f"{audit.url} - target keyword: {audit.target_keyword or 'not set'}")

st.divider()
st.markdown('<div class="si-section">Download</div>', unsafe_allow_html=True)
col_a, col_b, col_c = st.columns(3)
with col_a:
    st.download_button(
        "Download PDF",
        data=reporting.to_pdf_bytes(audit),
        file_name=reporting.safe_filename(audit.url, "pdf"),
        mime="application/pdf",
        icon=":material/picture_as_pdf:",
        width="stretch",
    )
with col_b:
    st.download_button(
        "Download CSV",
        data=reporting.to_csv_bytes(audit),
        file_name=reporting.safe_filename(audit.url, "csv"),
        mime="text/csv",
        icon=":material/table_view:",
        width="stretch",
    )
with col_c:
    st.download_button(
        "Download JSON",
        data=reporting.to_json_bytes(audit),
        file_name=reporting.safe_filename(audit.url, "json"),
        mime="application/json",
        icon=":material/data_object:",
        width="stretch",
    )

st.markdown('<div class="si-section">Persist to disk</div>', unsafe_allow_html=True)
target_dir = st.text_input(
    "Target directory",
    value=str(Path(reporting.REPORT_DIR)),
    help="Files are written here. Local disk only - no upload happens.",
)
if st.button("Write all three files", type="primary", icon=":material/save:"):
    try:
        paths = reporting.write_report_files(audit, Path(target_dir).expanduser())
    except OSError as exc:
        st.error(f"Could not write reports: {exc}", icon=":material/error:")
    else:
        st.success(f"Wrote {len(paths)} files to {target_dir}", icon=":material/check_circle:")
        st.dataframe(
            [{"Format": fmt.upper(), "Path": str(path)} for fmt, path in paths.items()],
            width="stretch",
            hide_index=True,
        )

st.divider()
left, right = st.columns([1, 1], gap="large")
with left:
    st.markdown('<div class="si-section">What the PDF contains</div>', unsafe_allow_html=True)
    for item in (
        "Header with URL, target keyword, score, grade and timestamp",
        "Category table: earned points out of the weight for each of the six categories",
        "Finding table ordered by severity, with recommendation and points at stake",
        "Provenance note naming the data source (live fetch, sample or modelled)",
    ):
        st.markdown(f"- {item}")
with right:
    st.markdown('<div class="si-section">Payload preview</div>', unsafe_allow_html=True)
    st.json(reporting.build_payload(audit), expanded=False)

st.divider()
st.markdown('<div class="si-section">Stored audit history</div>', unsafe_allow_html=True)
if history:
    st.dataframe(history, width="stretch", hide_index=True)
else:
    components.empty_state(
        "No stored audits yet.", "Run an audit from the SEO Auditor page and it will appear here."
    )
