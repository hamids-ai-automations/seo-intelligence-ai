"""Keyword Intelligence: seed to prioritised, intent-clustered keyword plan.

Difficulty, volume bands and CPC are modelled deterministically from the seed text so
the workflow is fully demonstrable offline. No third-party keyword volume API is bundled.
"""

from __future__ import annotations

import dataclasses
import json

import streamlit as st

from database import db
from modules import keywords, service
from modules.config import SUPPORTED_LANGUAGES, SUPPORTED_MARKETS
from ui import charts, components, state, theme

theme.inject()

settings = state.defaults()

theme.hero(
    "Keyword Intelligence",
    "Turn one seed into a clustered plan with intent, difficulty, opportunity score and the "
    "reasoning behind each ranking.",
    chip="modelled demand data",
)

with st.form("keyword_plan", border=True):
    top = st.columns([2, 1.6])
    seed = top[0].text_input("Seed keyword", value=settings.get("default_keyword", "") or "seo audit tool")
    niche = top[1].text_input(
        "Niche / product context", value="b2b saas", help="Used to bias clusters and suggestions."
    )
    bottom = st.columns([1.2, 1.2, 1])
    market = bottom[0].selectbox("Market", SUPPORTED_MARKETS)
    language = bottom[1].selectbox("Language", SUPPORTED_LANGUAGES)
    limit = bottom[2].slider("Ideas", min_value=8, max_value=40, value=20, step=4)
    build = st.form_submit_button("Build plan", type="primary", icon=":material/auto_awesome:")

if build:
    plan = service.keyword_dashboard(seed, market=market, language=language, niche=niche, limit=limit)
    payload = dataclasses.asdict(plan)
    plan_id = db.save_keyword_plan(
        json.loads(json.dumps(payload, default=str)),
        seed=plan.seed,
        market=plan.market,
        language=plan.language,
        niche=plan.niche,
        ideas=len(plan.ideas),
    )
    st.session_state["keyword_plan"] = plan
    st.session_state["keyword_plan_id"] = plan_id
    st.rerun()

plan = st.session_state.get("keyword_plan")
if plan is None:
    seed_value = settings.get("default_keyword", "") or "seo audit tool"
    plan = service.keyword_dashboard(seed_value, niche="b2b saas", limit=20)
    st.caption("Showing a starter plan for the default keyword. Edit the seed above to build your own.")

rows = keywords.plan_rows(plan)
hard = sum(1 for row in rows if row["difficulty_band"] == "hard")
components.kpi_strip(
    [
        ("Keywords", str(len(plan.ideas)), f"{plan.source} source"),
        (
            "Avg difficulty",
            f"{sum(row['difficulty'] for row in rows) / max(len(rows), 1):.0f}",
            f"{hard} in the hard band",
        ),
        (
            "Best opportunity",
            f"{max((row['opportunity'] for row in rows), default=0):.0f}",
            "0-100, higher is easier to win",
        ),
        ("Clusters", str(len(keywords.cluster_rollup(plan))), "head / niche / intent groups"),
    ]
)
st.caption(f"Seed '{plan.seed}' - {plan.market} - {plan.language} - niche '{plan.niche or '(none)'}'.")

st.divider()
left, right = st.columns([1.5, 1], gap="large")
with left:
    st.markdown('<div class="si-section">Prioritised keywords</div>', unsafe_allow_html=True)
    st.dataframe(
        [
            {
                "Keyword": row["keyword"],
                "Intent": row["intent"],
                "Cluster": row["cluster"],
                "Difficulty": row["difficulty"],
                "Volume": row["volume_band"],
                "CPC": row["cpc_band"],
                "Opportunity": row["opportunity"],
            }
            for row in rows
        ],
        width="stretch",
        hide_index=True,
        column_config={
            "Difficulty": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d"),
            "Opportunity": st.column_config.NumberColumn(format="%.1f"),
        },
    )
with right:
    st.markdown('<div class="si-section">Search intent mix</div>', unsafe_allow_html=True)
    charts.render(
        charts.intent_pie(keywords.intent_mix(plan)), height=230, alt="Keyword counts by search intent"
    )
    st.dataframe(keywords.cluster_rollup(plan), width="stretch", hide_index=True)

st.markdown('<div class="si-section">Difficulty versus opportunity</div>', unsafe_allow_html=True)
charts.render(
    charts.volume_bars(rows, limit=12),
    height=320,
    alt="Horizontal bars showing the twelve easiest keywords by inverse difficulty",
)

with st.expander("Why each keyword is ranked where it is", icon=":material/lightbulb:"):
    for row in rows[:10]:
        st.markdown(
            f"**{row['keyword']}** - {row['intent']} / {row['cluster']} - opportunity {row['opportunity']}"
        )
        st.caption(row["rationale"])

st.divider()
left, right = st.columns([1, 1], gap="large")
with left:
    st.markdown('<div class="si-section">Secondary keywords to weave in</div>', unsafe_allow_html=True)
    st.markdown(" ".join(f"`{kw}`" for kw in keywords.secondary_keywords(plan, limit=8)))
    st.caption("Supporting terms for H2s and body copy, not separate pages.")
with right:
    st.markdown('<div class="si-section">Export</div>', unsafe_allow_html=True)
    st.download_button(
        "Download plan as CSV",
        data="\n".join(
            [
                "keyword,intent,cluster,difficulty,volume_band,cpc_band,opportunity",
                *[
                    f'"{row["keyword"]}",{row["intent"]},{row["cluster"]},{row["difficulty"]},'
                    f"{row['volume_band']},{row['cpc_band']},{row['opportunity']}"
                    for row in rows
                ],
            ]
        ).encode("utf-8"),
        file_name=f"keyword-plan-{service.slugify(plan.seed) or 'plan'}.csv",
        mime="text/csv",
        icon=":material/download:",
        width="stretch",
    )
    if st.button("Send this keyword to the Content brief", icon=":material/arrow_forward:", width="stretch"):
        st.session_state["content_keyword"] = plan.seed
        st.switch_page("app_pages/content.py")

st.divider()
st.markdown('<div class="si-section">Saved plans</div>', unsafe_allow_html=True)
try:
    saved = db.list_keyword_plans(limit=10)
except Exception:  # noqa: BLE001
    saved = []
if saved:
    st.dataframe(saved, width="stretch", hide_index=True)
else:
    components.empty_state(
        "No saved plans yet.", "Build a plan above to persist it to the local SQLite history."
    )
