"""On-Page SEO Analyzer: the on-page check family plus the SERP snippet it produces.

The scoring numbers come straight from ``modules/auditor.py`` (the ``on_page``
category) and the keyword rows reuse the ``content_keyword_*`` findings, so this
page is a different lens on one audit rather than a second scorer.
"""

from __future__ import annotations

import html

import streamlit as st

from modules import auditor, samples, service
from modules.config import META_MAX, META_MIN, TITLE_MAX, TITLE_MIN
from ui import charts, components, state, theme

CATEGORY = "on_page"

theme.inject()

run = state.ensure_active_run()
audit = run.audit
facts = audit.facts
category = audit.category_map()[CATEGORY]
checks = tuple(finding for finding in audit.findings if finding.category == CATEGORY)
passed = sum(1 for finding in checks if finding.status == "pass")
percent = round(100 * category.earned / category.weight) if category.weight else 0
failed = auditor.prioritise(checks)

keyword_checks = tuple(finding for finding in audit.findings if finding.rule_id.startswith("content_keyword"))
title = facts.title.strip()
meta = facts.meta_description.strip()
h1_text = facts.h1[0].strip() if facts.h1 else ""


def _esc(text: str) -> str:
    return html.escape(text or "")


def _length_status(value: str, minimum: int, maximum: int) -> str:
    if not value:
        return "Missing"
    if len(value) < minimum:
        return "Too short"
    if len(value) > maximum:
        return "Too long"
    return "Good"


theme.hero(
    "On-Page SEO Analyzer",
    "Title, meta description, heading structure and social tags - what the result actually looks like in "
    f"search, measured against the {category.weight:g}-point on-page weight.",
    chip=f"on-page - {category.earned:g} / {category.weight:g} points",
)

components.kpi_strip(
    [
        ("On-page score", f"{category.earned:g} / {category.weight:g}", f"{percent}% of the on-page weight"),
        ("Checks passing", f"{passed} / {len(checks)}", f"{category.findings_failed} need attention"),
        ("Title", f"{len(title)} chars", f"target {TITLE_MIN}-{TITLE_MAX}"),
        ("Meta description", f"{len(meta)} chars", f"target {META_MIN}-{META_MAX}"),
    ]
)

st.caption(f"{audit.url} - target keyword: {audit.target_keyword or 'not set'} - source: {audit.source}")

st.divider()
left, right = st.columns([1, 1.9], gap="large")
with left:
    theme.section("On-page weight captured")
    charts.render(
        charts.score_gauge(percent, auditor.grade_for(percent, ((90, "A"), (80, "B"), (70, "C"), (60, "D"), (0, "F")))),
        height=230,
        alt="Gauge of earned on-page points as a share of the on-page weight",
    )
with right:
    theme.section("How the snippet would render")
    with st.container(border=True):
        st.caption(audit.url.replace("https://", "").replace("http://", "").rstrip("/"))
        if title:
            st.markdown(
                f'<div style="font-size:1.18rem;line-height:1.35;font-weight:600">{_esc(title)}</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div style="font-size:1.18rem;line-height:1.35;font-weight:600">'
                "No title tag - the search engine will invent one</div>",
                unsafe_allow_html=True,
            )
        if meta:
            st.markdown(
                f'<div style="font-size:0.9rem;line-height:1.5;margin-top:2px">{_esc(meta)}</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div style="font-size:0.9rem;line-height:1.5;margin-top:2px">'
                "No meta description - the engine will pull a random sentence instead.</div>",
                unsafe_allow_html=True,
            )
    st.caption(
        "Rendered from the crawled title and meta description, trimmed exactly as they were extracted - "
        "nothing is rewritten for display."
    )

st.divider()
theme.section("Field lengths against the targets")
st.dataframe(
    [
        {
            "Field": "Title",
            "Current": title or "(missing)",
            "Length": len(title),
            "Target": f"{TITLE_MIN}-{TITLE_MAX}",
            "Status": _length_status(title, TITLE_MIN, TITLE_MAX),
        },
        {
            "Field": "Meta description",
            "Current": meta or "(missing)",
            "Length": len(meta),
            "Target": f"{META_MIN}-{META_MAX}",
            "Status": _length_status(meta, META_MIN, META_MAX),
        },
        {
            "Field": "H1",
            "Current": h1_text or "(missing)",
            "Length": len(h1_text),
            "Target": "exactly one",
            "Status": "Good" if len(facts.h1) == 1 else ("Missing" if not facts.h1 else "Repeated"),
        },
        {
            "Field": "Social tags",
            "Current": f"{facts.social_tags} tag(s)",
            "Length": facts.social_tags,
            "Target": "Open Graph + Twitter",
            "Status": "Good" if facts.social_tags >= 2 else "Incomplete",
        },
    ],
    width="stretch",
    hide_index=True,
)

st.divider()
theme.section("What needs fixing")
if failed:
    components.finding_cards(failed, limit=12)
else:
    st.success("Every on-page check passes on this page.", icon=":material/check_circle:")

st.divider()
theme.section("All on-page checks")
st.dataframe(
    [
        {
            "Check": finding.title,
            "Status": auditor.STATUS_LABELS.get(finding.status, finding.status),
            "Severity": finding.severity.title(),
            "Points": round(finding.points * (1.0 - auditor.STATUS_MULTIPLIER.get(finding.status, 1.0)), 1),
            "Available": finding.points,
            "Evidence": finding.evidence,
            "What to do": finding.recommendation,
        }
        for finding in checks
    ],
    width="stretch",
    hide_index=True,
    column_config={
        "Points": st.column_config.NumberColumn(format="%.1f"),
        "Available": st.column_config.NumberColumn(format="%.1f"),
    },
)

st.divider()
theme.section("Heading outline")
if facts.headings:
    st.dataframe(
        [{"Level": f"H{level}", "Heading": text or "(empty)"} for level, text in facts.headings],
        width="stretch",
        hide_index=True,
    )
    st.caption(f"{len(facts.h1)} H1 tag(s), {len(facts.headings)} headings extracted in document order.")
else:
    components.empty_state("No headings were found on the page.", "A page without headings gives search engines nothing to outline.")

st.divider()
theme.section("Keyword targeting")
if not audit.target_keyword:
    components.empty_state(
        "No target keyword was set for this audit.",
        "Re-run the audit below with a keyword to score title, H1, description and body density.",
    )
elif keyword_checks:
    st.dataframe(
        [
            {
                "Placement": finding.title,
                "Status": auditor.STATUS_LABELS.get(finding.status, finding.status),
                "Points": round(finding.points * (1.0 - auditor.STATUS_MULTIPLIER.get(finding.status, 1.0)), 1),
                "Evidence": finding.evidence,
            }
            for finding in keyword_checks
        ],
        width="stretch",
        hide_index=True,
    )
    st.caption(
        "These checks belong to the content family in modules/auditor.py; they are shown here because "
        "keyword placement is on-page work, and the totals above stay scoped to the on-page category."
    )
else:
    components.empty_state("No keyword findings were produced.", "Set a target keyword and re-run the audit.")

st.divider()
theme.section("Score another page")
with st.form("onpage_audit", border=True):
    url_col, keyword_col = st.columns([2, 1.2])
    url = url_col.text_input("Page URL", value="", placeholder="https://example.com")
    keyword = keyword_col.text_input(
        "Target keyword",
        value=state.defaults().get("default_keyword", ""),
        help="Sets the four content_keyword_* checks shown above.",
    )
    sample_labels = dict(samples.SAMPLE_LABELS)
    sample_choice = st.selectbox(
        "…or score a bundled sample instead of crawling",
        options=["Live crawl"] + list(sample_labels.values()),
        index=0,
    )
    submit = st.form_submit_button("Run audit", type="primary", icon=":material/play_arrow:")

if submit:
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

theme.section("The seven on-page rules")
st.dataframe(
    [
        {"Rule": rule.rule_id, "Check": rule.title, "Severity": rule.severity.title(), "Points": rule.points}
        for rule in auditor.rules_for(CATEGORY)
    ],
    width="stretch",
    hide_index=True,
)

theme.footer()
