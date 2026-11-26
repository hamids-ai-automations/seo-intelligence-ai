"""About Developer: who built the app, how it is wired, and where to reach out.

Nothing on this page is mocked: the rule count, the category weights and the
installed package versions are read at render time, so the page cannot claim a
stack the app is not actually running.
"""

from __future__ import annotations

from importlib import metadata

import streamlit as st

from modules import auditor
from modules.config import (
    APP_NAME,
    APP_TAGLINE,
    APP_VERSION,
    AUTHOR_GITHUB,
    AUTHOR_NAME,
    AUTHOR_PORTFOLIO,
    CATEGORY_LABELS,
    CATEGORY_WEIGHTS,
    REPO_URL,
)
from ui import components, theme

theme.inject()

PACKAGES: tuple[tuple[str, str], ...] = (
    ("streamlit", "UI and navigation"),
    ("pandas", "Data tables"),
    ("numpy", "Numeric helpers"),
    ("altair", "Chart specs"),
    ("beautifulsoup4", "HTML parsing"),
    ("requests", "HTTP fetch with SSRF guards"),
    ("pydantic", "Settings validation"),
    ("reportlab", "PDF export"),
)


def _installed(package: str) -> str:
    try:
        return metadata.version(package)
    except metadata.PackageNotFoundError:
        return "not installed"


def _points(category: str) -> float:
    return round(sum(rule.points for rule in auditor.rules_for(category)), 1)


theme.hero(
    f"{AUTHOR_NAME}",
    "AI automation and Streamlit engineer. I build audit tooling where every number on screen can be traced "
    "back to a rule in the codebase - no black-box scores.",
    chip=f"{APP_NAME} v{APP_VERSION}",
)

components.kpi_strip(
    [
        ("Built by", AUTHOR_NAME, "solo build: rules, UI and reports"),
        ("Rules in the rubric", str(len(auditor.RULES)), "six weighted categories, 100 points total"),
        ("Categories", str(len(CATEGORY_WEIGHTS)), "technical through crawlability"),
        ("Data residency", "Local", "SQLite and files on the machine"),
    ]
)

st.caption(APP_TAGLINE)

st.divider()
left, right = st.columns([1, 1], gap="large")
with left:
    theme.section("What I build")
    for item in (
        "SEO and content intelligence tools that explain their own scoring.",
        "Streamlit applications wired for real deployment: navigation, caching, tests, CI.",
        "Automation that degrades honestly - a sample or an estimate is always labelled as such.",
    ):
        st.markdown(f"- {item}")
    st.markdown(
        f"This app is the reference build: {len(auditor.RULES)} deterministic rules, a fixed 100-point rubric "
        "in `modules/auditor.py`, and a UI that never invents a finding."
    )
with right:
    theme.section("How this app is put together")
    for item in (
        "`modules/` holds the Streamlit-free logic: auditor, parser, fetcher, PageSpeed, reporting.",
        "`app_pages/` holds one file per route, registered explicitly in `app.py` via `st.navigation`.",
        "`database/` stores audit history in local SQLite so reports can be replayed later.",
        "`tests/` and `scripts/smoke_pages.py` gate every change: invariants, SSRF guards, exports, rendering.",
    ):
        st.markdown(f"- {item}")

st.divider()
theme.section("Scoring model at a glance")
st.dataframe(
    [
        {
            "Category": CATEGORY_LABELS[category],
            "Points": CATEGORY_WEIGHTS[category],
            "Declared in rules": _points(category),
            "Rules": len(auditor.rules_for(category)),
        }
        for category in CATEGORY_WEIGHTS
    ],
    width="stretch",
    hide_index=True,
)
st.caption(
    f"Totals sum to {sum(CATEGORY_WEIGHTS.values())} points. A failed rule forfeits its points, an "
    "'Improve' verdict forfeits half, and skipped checks are removed from both sides of the fraction."
)

st.divider()
theme.section("Stack actually installed")
st.dataframe(
    [{"Package": package, "Installed": _installed(package), "Role": role} for package, role in PACKAGES],
    width="stretch",
    hide_index=True,
)

st.divider()
theme.section("Links")
link_left, link_middle, link_right = st.columns(3)
with link_left:
    st.link_button("GitHub profile", AUTHOR_GITHUB, icon=":material/code:", width="stretch")
with link_middle:
    st.link_button("Source repository", REPO_URL, icon=":material/folder_open:", width="stretch")
with link_right:
    st.link_button("Portfolio", AUTHOR_PORTFOLIO, icon=":material/language:", width="stretch")

st.caption(
    "For audit requests or a walkthrough of the scoring model, open an issue on the repository - the rubric "
    "and the report templates are both in the repo."
)

theme.footer()
