"""SEO Intelligence AI - Streamlit entry point.

Run locally with:  streamlit run app.py

Navigation is declared once here with ``st.navigation`` so the sidebar order is
intentional: audit first, then growth research, then assistance and configuration.
Each page module owns its own layout; shared visual language lives in ``ui/``.
"""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="SEO Intelligence AI",
    page_icon=":material/search_insights:",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "Get Help": "https://github.com/hamids-ai-automations/seo-intelligence-ai",
        "Report a bug": "https://github.com/hamids-ai-automations/seo-intelligence-ai/issues",
        "About": "SEO Intelligence AI - an offline-first SEO auditor and growth intelligence "
        "workspace built with Streamlit by Muhammad Hamid.",
    },
)

from database import db  # noqa: E402
from ui import theme  # noqa: E402

PAGES = {
    "Audit": [
        st.Page(
            "app_pages/home.py",
            title="Overview",
            icon=":material/space_dashboard:",
            url_path="overview",
            default=True,
        ),
        st.Page(
            "app_pages/auditor.py", title="SEO Auditor", icon=":material/fact_check:", url_path="auditor"
        ),
        st.Page(
            "app_pages/technical.py",
            title="Technical SEO Analyzer",
            icon=":material/settings_suggest:",
            url_path="technical",
        ),
        st.Page(
            "app_pages/onpage.py",
            title="On-Page SEO Analyzer",
            icon=":material/title:",
            url_path="on-page",
        ),
        st.Page(
            "app_pages/pagespeed.py",
            title="PageSpeed & Performance",
            icon=":material/speed:",
            url_path="pagespeed",
        ),
    ],
    "Growth intelligence": [
        st.Page(
            "app_pages/keywords.py", title="Keyword Intelligence", icon=":material/key:", url_path="keywords"
        ),
        st.Page(
            "app_pages/content.py",
            title="Content Intelligence",
            icon=":material/edit_note:",
            url_path="content",
        ),
        st.Page(
            "app_pages/competitors.py",
            title="Competitor Analysis",
            icon=":material/insights:",
            url_path="competitors",
        ),
        st.Page(
            "app_pages/backlinks.py",
            title="Backlink & Authority",
            icon=":material/hub:",
            url_path="backlinks",
        ),
    ],
    "Assist & deliver": [
        st.Page(
            "app_pages/assistant.py",
            title="AI SEO Assistant",
            icon=":material/smart_toy:",
            url_path="assistant",
        ),
        st.Page("app_pages/reports.py", title="Reports", icon=":material/description:", url_path="reports"),
    ],
    "Configure": [
        st.Page(
            "app_pages/settings.py",
            title="Settings & Integrations",
            icon=":material/settings:",
            url_path="settings",
        ),
    ],
    "About": [
        st.Page(
            "app_pages/about.py",
            title="About Developer",
            icon=":material/person:",
            url_path="about",
        ),
    ],
}


def main() -> None:
    theme.inject()
    theme.sidebar_identity()
    try:
        db.init_db()
    except Exception as exc:  # noqa: BLE001 - surface DB problems instead of dying silently
        st.sidebar.warning(
            f"SQLite unavailable ({exc.__class__.__name__}); history is disabled for this session."
        )

    navigation = st.navigation(PAGES, position="sidebar", expanded=True)
    navigation.run()
    theme.footer()


main()
