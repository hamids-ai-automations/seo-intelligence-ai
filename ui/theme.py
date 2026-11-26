"""Visual system: one CSS block, a hero header, and status badges.

Everything here is theme-aware: cards use translucent slate overlays instead of
hard-coded backgrounds, so the same CSS reads correctly in light and dark mode
(the palette itself is defined in .streamlit/config.toml).
"""

from __future__ import annotations

import streamlit as st

BRAND = "SEO Intelligence AI"
TAGLINE = "Audit, prioritise and compound organic growth - with evidence for every point."

GRADE_COLORS: dict[str, str] = {
    "A": "#059669",
    "B": "#0D9488",
    "C": "#D97706",
    "D": "#EA580C",
    "F": "#DC2626",
}

SEVERITY_COLORS: dict[str, str] = {
    "critical": "#DC2626",
    "high": "#EA580C",
    "medium": "#D97706",
    "low": "#0284C7",
    "info": "#64748B",
    "pass": "#059669",
}

_CSS = """
<style>
/* ---- layout rhythm -------------------------------------------------- */
.si-hero {
    border: 1px solid rgba(148,163,184,.35);
    background: linear-gradient(120deg, rgba(13,148,136,.14), rgba(29,78,216,.08) 60%, transparent);
    border-radius: 10px;
    padding: 18px 22px 16px 22px;
    margin-bottom: 14px;
}
.si-hero h1 { font-size: 1.55rem; margin: 0 0 4px 0; letter-spacing: -0.01em; }
.si-hero p { margin: 0; opacity: .78; font-size: .92rem; }
.si-hero .si-chip {
    display: inline-block; margin-top: 10px; padding: 2px 10px; border-radius: 999px;
    font-size: .72rem; font-weight: 600; letter-spacing: .04em; text-transform: uppercase;
    border: 1px solid rgba(148,163,184,.45); opacity: .9;
}

/* ---- metric strip --------------------------------------------------- */
.si-kpi {
    border: 1px solid rgba(148,163,184,.32);
    border-radius: 8px; padding: 12px 14px; height: 100%;
    background: rgba(148,163,184,.06);
}
.si-kpi .label { font-size: .72rem; text-transform: uppercase; letter-spacing: .06em; opacity: .7; }
.si-kpi .value { font-size: 1.5rem; font-weight: 700; line-height: 1.2; margin-top: 2px; }
.si-kpi .hint { font-size: .74rem; opacity: .68; margin-top: 2px; }

/* ---- score ring ----------------------------------------------------- */
.si-ring {
    --pct: 0; --ring: #0D9488;
    width: 132px; height: 132px; border-radius: 50%;
    background: conic-gradient(var(--ring) calc(var(--pct) * 1%), rgba(148,163,184,.22) 0);
    display: grid; place-items: center; margin: 0 auto;
}
.si-ring > div {
    width: 104px; height: 104px; border-radius: 50%;
    background: var(--background-color, #ffffff);
    display: grid; place-items: center; text-align: center;
}
.si-ring .score { font-size: 1.9rem; font-weight: 700; line-height: 1; }
.si-ring .grade { font-size: .74rem; letter-spacing: .08em; text-transform: uppercase; opacity: .7; }

/* ---- badges --------------------------------------------------------- */
.si-badge {
    display: inline-block; padding: 1px 8px; border-radius: 999px;
    font-size: .7rem; font-weight: 600; letter-spacing: .03em; text-transform: uppercase;
    border: 1px solid currentColor;
}
.si-finding {
    border-left: 3px solid currentColor; padding: 8px 12px; margin-bottom: 8px;
    border-radius: 0 6px 6px 0; background: rgba(148,163,184,.07);
}
.si-finding .t { font-weight: 600; font-size: .9rem; }
.si-finding .d { font-size: .82rem; opacity: .82; margin-top: 2px; }
.si-finding .r { font-size: .82rem; margin-top: 4px; }
.si-muted { font-size: .78rem; opacity: .62; }
.si-section { font-size: .78rem; text-transform: uppercase; letter-spacing: .08em; opacity: .65; margin: 18px 0 6px 0; }
.si-footer { margin-top: 28px; padding-top: 10px; border-top: 1px solid rgba(148,163,184,.3);
    font-size: .74rem; opacity: .6; display: flex; flex-wrap: wrap; gap: 6px; justify-content: space-between; }
.si-notice { font-size: .82rem; padding: 8px 12px; border-radius: 6px; border: 1px dashed rgba(148,163,184,.5);
    background: rgba(148,163,184,.07); margin-bottom: 8px; }
[data-testid="stSidebarNav"] span { font-size: .9rem; }
</style>
"""


def inject() -> None:
    """Call once per page render (cheap: Streamlit dedupes identical markdown)."""
    st.markdown(_CSS, unsafe_allow_html=True)


def hero(title: str, subtitle: str = "", chip: str = "") -> None:
    chip_html = f'<div class="si-chip">{chip}</div>' if chip else ""
    st.markdown(
        f'<div class="si-hero"><h1>{title}</h1><p>{subtitle}</p>{chip_html}</div>',
        unsafe_allow_html=True,
    )


def section(label: str) -> None:
    st.markdown(f'<div class="si-section">{label}</div>', unsafe_allow_html=True)


def grade_color(grade: str) -> str:
    return GRADE_COLORS.get((grade or "").strip().upper()[:1], "#0D9488")


def severity_color(severity: str) -> str:
    return SEVERITY_COLORS.get((severity or "").strip().lower(), "#64748B")


def badge(text: str, color: str) -> str:
    return f'<span class="si-badge" style="color:{color}">{text}</span>'


def footer() -> None:
    st.markdown(
        '<div class="si-footer"><span>Built by Muhammad Hamid - AI automation and Streamlit engineer</span>'
        "<span>Every score is traceable to a rule in <code>modules/auditor.py</code></span></div>",
        unsafe_allow_html=True,
    )


def sidebar_identity() -> None:
    with st.sidebar:
        st.markdown(
            f"**{BRAND}**  \n<span class='si-muted'>SEO audits, keyword plans and AI guidance in one place.</span>",
            unsafe_allow_html=True,
        )
        st.divider()
