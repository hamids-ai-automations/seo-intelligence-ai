"""Content Intelligence: audit a draft, then get a brief you can hand to a writer."""

from __future__ import annotations

import json

import streamlit as st

from database import db
from modules import content, service
from ui import components, state, theme

theme.inject()

settings = state.defaults()
preset_keyword = st.session_state.get("content_keyword", settings.get("default_keyword", ""))

theme.hero(
    "Content Intelligence",
    "Paste a draft to measure length, readability, keyword density and heading structure - "
    "then generate a brief with a title, meta description and section outline.",
    chip="rules based, no key required",
)

tab_analyze, tab_brief = st.tabs(["Analyse a draft", "Generate a brief"])

with tab_analyze:
    with st.form("draft_form", border=True):
        head = st.columns([1.4, 1, 1])
        keyword = head[0].text_input("Target keyword", value=preset_keyword)
        title = head[1].text_input("Title tag", value="", placeholder="Paste the live title")
        meta = head[2].text_input("Meta description", value="", placeholder="Paste the live description")
        draft = st.text_area(
            "Draft (Markdown)",
            height=260,
            placeholder="# H1 heading\n\nIntro paragraph…\n\n## Section\n\nBody copy…",
        )
        analyse = st.form_submit_button("Analyse draft", type="primary", icon=":material/analytics:")

    if analyse:
        st.session_state["draft_result"] = (
            draft,
            keyword,
            title,
            meta,
            service.content_analysis(draft, keyword, title=title, meta=meta),
        )

    stored = st.session_state.get("draft_result")
    if stored:
        draft, keyword, title, meta, (analysis, brief) = stored
        components.kpi_strip(
            [
                ("Words", str(analysis.word_count), "target 900-1,600 for a pillar page"),
                ("Readability", f"{analysis.readability:.0f}", analysis.readability_label),
                ("Keyword density", f"{analysis.keyword_density:.2f}%", "healthy band 0.4-3.0%"),
                ("Heading issues", str(len(analysis.heading_issues)), "skipped levels or missing H1"),
            ]
        )
        st.caption(analysis.density_note)

        left, right = st.columns([1, 1], gap="large")
        with left:
            st.markdown('<div class="si-section">Title and meta length</div>', unsafe_allow_html=True)
            st.dataframe(
                [
                    {
                        "Element": "Title tag",
                        "Characters": analysis.title_length,
                        "Target": "50-60",
                        "Status": "ok" if 50 <= analysis.title_length <= 60 else "adjust",
                    },
                    {
                        "Element": "Meta description",
                        "Characters": analysis.meta_length,
                        "Target": "140-160",
                        "Status": "ok" if 140 <= analysis.meta_length <= 160 else "adjust",
                    },
                ],
                width="stretch",
                hide_index=True,
            )
            st.caption("Lengths come from the values you pasted; empty fields report 0.")
        with right:
            st.markdown('<div class="si-section">Heading structure</div>', unsafe_allow_html=True)
            if analysis.heading_issues:
                st.dataframe(
                    [
                        {"Level": f"H{issue.level}", "Heading": issue.text, "Issue": issue.issue}
                        for issue in analysis.heading_issues
                    ],
                    width="stretch",
                    hide_index=True,
                )
            else:
                st.success("No heading problems detected in this draft.", icon=":material/check_circle:")
    else:
        components.empty_state(
            "No draft analysed yet.",
            "Paste Markdown above and run the analysis - everything stays in this session.",
        )

with tab_brief:
    with st.form("brief_form", border=True):
        cols = st.columns([1.6, 1])
        brief_keyword = cols[0].text_input("Primary keyword", value=preset_keyword, key="brief_keyword")
        generate = cols[1].form_submit_button(
            "Generate brief", type="primary", icon=":material/auto_awesome:"
        )

    if generate:
        brief = content.build_brief(brief_keyword)
        db.save_content_brief(
            brief.to_dict(), primary_keyword=brief.primary_keyword, intent=brief.search_intent
        )
        st.session_state["content_brief"] = brief

    brief = st.session_state.get("content_brief")
    if brief is None:
        brief = content.build_brief(preset_keyword or "seo audit tool")
        st.caption("Showing a starter brief for the default keyword.")

    st.markdown('<div class="si-section">Brief</div>', unsafe_allow_html=True)
    meta_cols = st.columns([1.3, 1])
    meta_cols[0].markdown(f"**Primary keyword** {brief.primary_keyword}")
    meta_cols[0].markdown(f"**Search intent** {brief.search_intent}")
    meta_cols[0].markdown(f"**Suggested title** {brief.suggested_title}")
    meta_cols[0].markdown(f"**Suggested meta** {brief.suggested_meta}")
    meta_cols[1].markdown("**Secondary keywords**")
    meta_cols[1].markdown(" ".join(f"`{kw}`" for kw in brief.secondary_keywords))

    st.markdown('<div class="si-section">Outline</div>', unsafe_allow_html=True)
    st.dataframe(
        [{"Heading": heading, "Purpose": purpose} for heading, purpose in brief.outline],
        width="stretch",
        hide_index=True,
    )

    left, right = st.columns([1, 1], gap="large")
    with left:
        st.markdown('<div class="si-section">Talking points</div>', unsafe_allow_html=True)
        for point in brief.talking_points:
            st.markdown(f"- {point}")
    with right:
        st.markdown('<div class="si-section">Internal link ideas</div>', unsafe_allow_html=True)
        for idea in brief.internal_link_ideas:
            st.markdown(f"- {idea}")

    markdown_brief = content.brief_to_markdown(brief)
    st.download_button(
        "Download brief as Markdown",
        data=markdown_brief.encode("utf-8"),
        file_name=f"brief-{service.slugify(brief.primary_keyword) or 'content'}.md",
        mime="text/markdown",
        icon=":material/download:",
        width="stretch",
    )
    with st.expander("Title and meta alternatives", icon=":material/alternate_email:"):
        st.markdown("**Titles**")
        for item in content.suggest_titles(brief.primary_keyword):
            st.markdown(f"- {item} ({len(item)} chars)")
        st.markdown("**Meta descriptions**")
        for item in content.suggest_meta(brief.primary_keyword):
            st.markdown(f"- {item} ({len(item)} chars)")

    with st.expander("Raw brief JSON", icon=":material/data_object:"):
        st.code(json.dumps(brief.to_dict(), indent=2, ensure_ascii=False), language="json")
