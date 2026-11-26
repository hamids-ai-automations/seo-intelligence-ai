"""Technical SEO Analyzer: the technical check family in isolation.

Everything on this page is read from the same 100-point audit the SEO Auditor
page produces. No rule is re-implemented here: the findings, the points and the
evidence all come from ``modules/auditor.py``, so the technical family shown
here can never drift away from the headline score.
"""

from __future__ import annotations

import streamlit as st

from modules import auditor, samples, service
from ui import charts, components, state, theme

CATEGORY = "technical"

theme.inject()

run = state.ensure_active_run()
audit = run.audit
facts = audit.facts
category = audit.category_map()[CATEGORY]
checks = tuple(finding for finding in audit.findings if finding.category == CATEGORY)
passed = sum(1 for finding in checks if finding.status == "pass")
percent = round(100 * category.earned / category.weight) if category.weight else 0
failed = auditor.prioritise(checks)

https_check = next((finding for finding in checks if finding.rule_id == "tech_https"), None)
robots_check = next((finding for finding in checks if finding.rule_id == "tech_robots_meta"), None)
meta_robots = (facts.meta_robots or "not set").strip() or "not set"

theme.hero(
    "Technical SEO Analyzer",
    "HTTPS, canonical, robots meta, viewport, structured data and language - the six checks that decide "
    f"whether search engines can trust and render the page. Worth {category.weight:g} of the 100 points.",
    chip=f"technical - {category.earned:g} / {category.weight:g} points",
)

components.kpi_strip(
    [
        ("Technical score", f"{category.earned:g} / {category.weight:g}", f"{percent}% of the technical weight"),
        ("Checks passing", f"{passed} / {len(checks)}", f"{category.findings_failed} need attention"),
        (
            "HTTPS",
            "Secure" if https_check is not None and https_check.status == "pass" else "Not secure",
            "URL served with a valid https scheme",
        ),
        ("Robots meta", meta_robots, "index / follow directives"),
    ]
)

st.caption(f"{audit.url} - source: {audit.source} - audited {audit.created_at[:16]}")

st.divider()
left, right = st.columns([1, 1.6], gap="large")
with left:
    theme.section("Technical weight captured")
    charts.render(
        charts.score_gauge(percent, auditor.grade_for(percent, ((90, "A"), (80, "B"), (70, "C"), (60, "D"), (0, "F")))),
        height=230,
        alt="Gauge of earned technical points as a share of the technical weight",
    )
    st.caption(
        f"{category.earned:g} of {category.weight:g} technical points earned. "
        "A partial pass earns half the points of that rule."
    )
with right:
    theme.section("Points earned per check")
    measured = [finding for finding in checks if finding.status != "skip"]
    if measured:
        charts.render(
            charts.category_bars(
                [
                    {
                        "Category": finding.title,
                        "Earned": round(finding.points * (1.0 - auditor.STATUS_MULTIPLIER.get(finding.status, 1.0)), 1),
                        "Weight": finding.points,
                    }
                    for finding in measured
                ]
            ),
            height=300,
            alt="Bar chart of earned points against available points for each technical check",
        )
    else:
        components.empty_state("No technical checks were measurable.", "Re-run the audit with network access enabled.")

st.divider()
theme.section("What needs fixing")
if failed:
    components.finding_cards(failed, limit=12)
else:
    st.success("Every technical check passes on this page.", icon=":material/check_circle:")

st.divider()
theme.section("All technical checks")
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
theme.section("What the crawler observed")
st.dataframe(
    [
        {"Signal": "Final URL", "Value": facts.final_url or facts.url},
        {"Signal": "HTTP status", "Value": str(facts.status_code)},
        {"Signal": "HTML size", "Value": f"{facts.html_bytes:,} bytes"},
        {"Signal": "HTTPS", "Value": "yes" if facts.has_https else "no"},
        {"Signal": "Canonical", "Value": facts.canonical or "not declared"},
        {"Signal": "Robots meta", "Value": facts.meta_robots or "not declared"},
        {"Signal": "Viewport", "Value": facts.viewport or "not declared"},
        {"Signal": "HTML lang", "Value": facts.lang or "not declared"},
        {"Signal": "JSON-LD blocks", "Value": str(facts.jsonld_blocks)},
        {"Signal": "Social tags", "Value": str(facts.social_tags)},
    ],
    width="stretch",
    hide_index=True,
)

with st.expander("Crawl directives and robots.txt", icon=":material/travel_explore:"):
    st.markdown(f"- robots.txt status: **{run.robots_status}**")
    st.markdown(f"- sitemap declared: **{'yes' if run.sitemap_available else 'no'}**")
    if run.robots_text.strip():
        st.code(run.robots_text[:2000], language="text")
    else:
        st.caption("No robots.txt body was retrieved for this audit.")
    if run.notices:
        st.markdown("**Notices recorded during the audit**")
        for note in run.notices:
            st.markdown(f"- {note}")

st.divider()
theme.section("Score another page")
with st.form("technical_audit", border=True):
    url_col, keyword_col = st.columns([2, 1.2])
    url = url_col.text_input("Page URL", value="", placeholder="https://example.com")
    keyword = keyword_col.text_input("Target keyword", value=state.defaults().get("default_keyword", ""))
    sample_labels = dict(samples.SAMPLE_LABELS)
    sample_choice = st.selectbox(
        "…or score a bundled sample instead of crawling",
        options=["Live crawl"] + list(sample_labels.values()),
        index=0,
        help="Sampling keeps every technical check demonstrable without network access.",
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

theme.section("The six technical rules")
st.dataframe(
    [
        {"Rule": rule.rule_id, "Check": rule.title, "Severity": rule.severity.title(), "Points": rule.points}
        for rule in auditor.rules_for(CATEGORY)
    ],
    width="stretch",
    hide_index=True,
)

theme.footer()
