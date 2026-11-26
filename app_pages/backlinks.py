"""Backlink & Authority: referring domain profile, anchor balance and an outreach plan."""

from __future__ import annotations

import dataclasses

import streamlit as st

from database import db
from modules import backlinks, competitors
from ui import charts, components, state, theme

theme.inject()

theme.hero(
    "Backlink & Authority",
    "Referring domains, dofollow balance and anchor distribution for a domain - plus the "
    "outreach motions that actually compound.",
    chip="modelled link graph",
)

with st.form("backlink_form", border=True):
    left, right = st.columns([2.2, 1])
    default_domain = competitors.clean_domain(state.ensure_active_run().audit.url) or "example.com"
    domain = left.text_input("Domain", value=default_domain, help="Root domain only; paths are stripped.")
    enrich = right.number_input(
        "Referring domains",
        min_value=0,
        max_value=500000,
        value=0,
        step=50,
        help="Leave 0 to use the deterministic model. Enter a real count from Search Console or Ahrefs.",
    )
    load = right.form_submit_button("Build profile", type="primary", icon=":material/hub:")

if load:
    profile = backlinks.build_profile(domain.strip(), referring_domains=int(enrich) or None)
    payload = dataclasses.asdict(profile) if dataclasses.is_dataclass(profile) else dict(profile)
    for key, value in list(payload.items()):
        if isinstance(value, tuple):
            payload[key] = list(value)
    db.save_backlink_profile(
        payload,
        domain=profile.domain,
        referring_domains=profile.referring_domains,
        authority_score=profile.authority_score,
    )
    st.session_state["backlink_profile"] = profile
    st.rerun()

profile = st.session_state.get("backlink_profile")
if profile is None:
    profile = backlinks.build_profile(default_domain)
    st.caption("Showing a modelled profile for the active audit domain. Submit the form to build your own.")

components.kpi_strip(
    [
        ("Authority", f"{profile.authority_score:.0f}", backlinks.authority_label(profile.authority_score)),
        ("Referring domains", f"{profile.referring_domains:,}", "unique sites linking in"),
        (
            "Total backlinks",
            f"{profile.total_backlinks:,}",
            f"{profile.total_backlinks / max(profile.referring_domains, 1):.1f} links per domain",
        ),
        ("Dofollow", f"{profile.dofollow_ratio:.0%}", "healthy range 60-80%"),
    ]
)
st.caption(f"Source: {profile.source}. {backlinks.health_notes(profile)}")

st.divider()
left, right = st.columns([1.15, 1], gap="large")
with left:
    st.markdown('<div class="si-section">Referring domain growth</div>', unsafe_allow_html=True)
    series = backlinks.growth_series(profile)
    charts.render(
        charts.history_line(
            [{"created_at": point["month"], "score": point["referring_domains"]} for point in series]
        ),
        height=250,
        alt="Line chart of referring domains per month",
    )
    st.caption(f"About {profile.new_per_month} new referring domains per month in this model.")
with right:
    st.markdown('<div class="si-section">Anchor text balance</div>', unsafe_allow_html=True)
    charts.render(
        charts.anchor_bars(backlinks.anchor_rows(profile)),
        height=250,
        alt="Current versus target anchor text share by anchor type",
    )

st.markdown('<div class="si-section">Anchor mix detail</div>', unsafe_allow_html=True)
st.dataframe(backlinks.anchor_rows(profile), width="stretch", hide_index=True)

st.divider()
left, right = st.columns([1, 1], gap="large")
with left:
    st.markdown('<div class="si-section">Top referring domains</div>', unsafe_allow_html=True)
    st.dataframe(
        [{"Domain": item, "Type": "modelled"} for item in profile.top_domains],
        width="stretch",
        hide_index=True,
    )
    st.caption(
        "Modelled domains are illustrative labels, not discovered live links. Connect a backlink API before quoting."
    )
with right:
    st.markdown('<div class="si-section">Outreach playbook</div>', unsafe_allow_html=True)
    for item in backlinks.outreach_playbook(limit=6):
        st.markdown(f"- {item}")

st.divider()
st.markdown('<div class="si-section">Saved profiles</div>', unsafe_allow_html=True)
try:
    saved = db.list_backlink_profiles(limit=10)
except Exception:  # noqa: BLE001
    saved = []
if saved:
    st.dataframe(saved, width="stretch", hide_index=True)
else:
    components.empty_state("No profiles saved yet.", "Build a profile above to store it locally.")
