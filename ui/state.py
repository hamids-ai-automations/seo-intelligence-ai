"""Session-state helpers shared by every page.

One audit is "active" at a time. Pages read it from here, and the Settings page
writes the persisted defaults back through :func:`defaults`.
"""

from __future__ import annotations

import streamlit as st

from database import db
from modules import service
from modules.service import AuditRun

ACTIVE_RUN_KEY = "active_audit_run"
DEFAULT_SAMPLE = "novastore"

DEFAULT_SETTINGS: dict[str, str] = {
    "default_keyword": "help desk software",
    "allow_network": "true",
    "pagespeed_strategy": "mobile",
    "default_market": "United States",
    "default_language": "English",
}


def defaults() -> dict[str, str]:
    """Persisted settings with code-level fallbacks (never raises)."""
    try:
        stored = db.all_settings()
    except Exception:  # noqa: BLE001 - a broken DB must not block rendering
        stored = {}
    merged = dict(DEFAULT_SETTINGS)
    merged.update({key: str(value) for key, value in stored.items() if str(value) != ""})
    return merged


def network_allowed() -> bool:
    return defaults().get("allow_network", "true").lower() in {"1", "true", "yes", "on"}


def active_run() -> AuditRun | None:
    run = st.session_state.get(ACTIVE_RUN_KEY)
    return run if isinstance(run, AuditRun) else None


def set_active_run(run: AuditRun) -> None:
    st.session_state[ACTIVE_RUN_KEY] = run


def ensure_active_run() -> AuditRun:
    """Lazily build a sample audit so no page is ever blank on first visit."""
    run = active_run()
    if run is None:
        keyword = defaults().get("default_keyword", "")
        run = service.run_audit("", keyword, sample_key=DEFAULT_SAMPLE, persist=True)
        set_active_run(run)
    return run
