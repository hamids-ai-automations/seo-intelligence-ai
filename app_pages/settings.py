"""Settings & Integrations: keys, network posture, storage and demo data."""

from __future__ import annotations

import streamlit as st

from database import db
from modules import config, llm
from ui import theme

theme.inject()

theme.hero(
    "Settings & Integrations",
    "Everything here is optional. The app runs fully offline; keys only switch on live data and "
    "model-backed answers.",
    chip="offline by default",
)

statuses = llm.key_statuses()

st.markdown('<div class="si-section">Integration status</div>', unsafe_allow_html=True)
st.dataframe(
    [
        {
            "Integration": status.name,
            "Environment variable": status.env_var,
            "Status": "connected" if status.present else "not configured",
            "Source": status.source,
            "Value": status.masked or "-",
        }
        for status in statuses
    ],
    width="stretch",
    hide_index=True,
)

health = llm.health_check()
st.caption(
    f"Gemini assistant: {'enabled' if health.get('configured') else 'offline knowledge base'}. "
    "PageSpeed Insights works without a key at a lower rate limit; adding one raises the quota."
)

with st.expander("How to add keys", icon=":material/key:"):
    st.markdown(
        "Create `.streamlit/secrets.toml` next to `app.py` - it is already git-ignored - or set the "
        "environment variables before launching Streamlit."
    )
    st.code(
        'GEMINI_API_KEY = "your-gemini-key"\nPAGESPEED_API_KEY = "your-pagespeed-key"',
        language="toml",
    )
    st.caption(
        "On Streamlit Community Cloud add the same values under App settings -> Secrets. "
        "Keys are read at request time and never written to SQLite or the reports."
    )

st.divider()
st.markdown('<div class="si-section">Network posture</div>', unsafe_allow_html=True)
saved_allow = db.get_setting("allow_network", "0") == "1"
allow = st.toggle(
    "Allow outbound HTTP by default",
    value=saved_allow,
    help="Off keeps every tool on deterministic sample data. Each page can still override per run.",
)
if allow != saved_allow:
    db.set_setting("allow_network", "1" if allow else "0")
    st.toast("Network default saved.", icon=":material/check_circle:")

st.caption(
    "Fetches are limited to public http/https URLs, capped in size and time, and blocked from "
    "private or loopback hosts when the guard is enabled."
)

st.divider()
st.markdown('<div class="si-section">Storage</div>', unsafe_allow_html=True)
counts = db.table_counts()
left, right = st.columns([1, 1], gap="large")
with left:
    st.dataframe(
        [{"Table": table, "Rows": rows} for table, rows in counts.items()],
        width="stretch",
        hide_index=True,
    )
    st.caption(f"SQLite file: {db.db_path()} - {db.database_size_kb():.1f} KB")
with right:
    st.markdown("**Danger zone**")
    st.caption("Deletes every stored audit, plan, brief, snapshot and profile in the local database.")
    confirm = st.checkbox("I understand this clears local data", key="reset_confirm")
    if st.button("Reset local data", disabled=not confirm, icon=":material/restart_alt:"):
        db.reset_demo_data()
        st.session_state.pop("assistant_thread", None)
        st.success(
            "Local data cleared. Sample data will be regenerated on the next audit.",
            icon=":material/check_circle:",
        )
        st.rerun()

st.divider()
st.markdown('<div class="si-section">Application</div>', unsafe_allow_html=True)
st.dataframe(
    [
        {"Setting": "App", "Value": config.APP_NAME},
        {"Setting": "Version", "Value": config.APP_VERSION},
        {
            "Setting": "Scoring model",
            "Value": "100 points: Tech 25 / On-page 25 / Content 20 / Performance 15 / Accessibility 10 / Crawlability 5",
        },
        {"Setting": "Author", "Value": config.AUTHOR_NAME},
        {"Setting": "Repository", "Value": config.REPO_URL},
    ],
    width="stretch",
    hide_index=True,
)

theme.footer()
