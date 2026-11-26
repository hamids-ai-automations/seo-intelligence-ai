"""AI SEO Assistant backend.

Design constraints that shape this module:

* No key, no network: :func:`ask` never raises. It returns an
  :class:`LLMAnswer` with ``ok=False`` and a human-readable reason, and the page
  then calls :func:`offline_answer` so the demo still produces useful guidance.
* Keys are read from environment variables or ``.streamlit/secrets.toml`` and are
  never written to the database, the logs, or the UI (only a masked hint).
* The offline answer is a curated playbook keyed on intent, and it can quote the
  live audit (score, category gaps, top findings) so the answer is specific.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass

from modules.models import AuditResult

GEMINI_KEY_ENV = "GEMINI_API_KEY"
OPENAI_KEY_ENV = "OPENAI_API_KEY"
PSI_KEY_ENV = "PAGESPEED_API_KEY"

GEMINI_MODEL = os.getenv("SEOINTEL_GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
REQUEST_TIMEOUT_SECONDS = 45

SYSTEM_PROMPT = (
    "You are a senior technical SEO consultant embedded in a Streamlit analytics app. "
    "Answer with concrete, prioritised actions a small team can ship within two weeks. "
    "Never invent crawl data, backlink counts or ranking positions: rely only on the "
    "audit facts given in the context. Prefer short paragraphs and numbered steps. "
    "Call out when a recommendation depends on data the app does not have."
)

_OFFLINE_PLAYBOOK: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...] = (
    (
        ("priorit", "first", "order", "roadmap", "what should i"),
        (
            "Work the list in this order: (1) anything Critical - indexation and HTTPS blockers first, "
            "because content work on an unindexable page is wasted; (2) High findings that repeat across "
            "templates, since one template fix earns the points on every URL; (3) Medium items in the "
            "heaviest category gap; (4) Low/Recommended as a backlog groomed weekly.",
            "Size each fix in hours before you schedule it. If a fix needs more than a day, split it: "
            "ship the schema field today, the copy rewrite tomorrow.",
            "Re-run the audit after each batch and record the score delta - that delta is your report card.",
        ),
    ),
    (
        ("explain", "what does", "mean", "why is"),
        (
            "Each finding in the table carries the rule that produced it, the evidence scraped from the page, "
            "and the points it removed. The rule id maps 1:1 to a check in modules/auditor.py, so the reasoning "
            "is auditable rather than opaque.",
            "Points are deducted from the category weight (Technical 25, On-page 25, Content 20, Performance 15, "
            "Accessibility 10, Crawlability 5); the total is capped at 100 and a category can never go below zero.",
        ),
    ),
    (
        ("technical", "crawl", "index", "canonical", "robots", "sitemap", "https"),
        (
            "Confirm the page returns 200 and the canonical points at itself; a canonical that points elsewhere "
            "removes the page from the index as surely as a noindex tag.",
            "Check robots.txt allows the crawler that matters to you - including AI crawlers if you want citations "
            "in AI answers - and that the sitemap is declared and returns 200.",
            "Keep one H1, a self-referencing canonical, and structured data that matches the visible page.",
        ),
    ),
    (
        ("performance", "speed", "lcp", "cls", "inp", "pagespeed", "core web vitals"),
        (
            "LCP is usually an image or a font: preload the hero image, serve it as WebP/AVIF, and never lazy-load "
            "the element above the fold.",
            "CLS is usually a late-injected banner or a font swap: reserve the space and use font-display: swap with "
            "a matched fallback metric.",
            "INP is usually main-thread work on interaction: break long tasks, defer third-party tags, and ship less JS.",
        ),
    ),
    (
        ("content", "keyword", "brief", "density", "title", "meta"),
        (
            "Match the page to one dominant intent. Commercial queries need proof, pricing context and a CTA; "
            "informational queries need a direct answer in the first 60 words and scannable subheads.",
            "Keep titles 30-60 characters and meta descriptions 70-160; write the benefit before the brand.",
            "Aim for 0.4-3% keyword density using natural variants - above that, rewrite rather than repeat.",
        ),
    ),
    (
        ("backlink", "authority", "link building", "outreach", "referring"),
        (
            "Pursue links that a reader would click: tools, original benchmarks, and partner pages. Directory volume "
            "does not move rankings the way a single relevant editorial link does.",
            "Keep the anchor mix mostly brand and naked URL; exact-match anchors above ~10% look manufactured.",
            "Track referring domains per month, not total links - one new reputable domain beats fifty sitewide footer links.",
        ),
    ),
    (
        ("accessib", "aria", "contrast", "alt"),
        (
            'Every image needs meaningful alt text (or alt="" when decorative), every input needs a label, '
            "and contrast must clear 4.5:1 for body text.",
            "Accessibility fixes are also SEO fixes: labelled controls and semantic landmarks are exactly what "
            "crawlers use to understand page structure.",
        ),
    ),
)

_CONTEXT_LIMIT = 6000


@dataclass(frozen=True, slots=True)
class KeyStatus:
    """Presence of one integration key, safe to render in the UI."""

    name: str
    env_var: str
    present: bool
    source: str
    masked: str


@dataclass(frozen=True, slots=True)
class LLMAnswer:
    """Result of an assistant call; ``ok=False`` always carries a reason."""

    text: str
    provider: str
    model: str = ""
    ok: bool = False
    error: str = ""
    fallback_used: bool = False


def _streamlit_secret(name: str) -> str:
    """Read a key from .streamlit/secrets.toml without requiring Streamlit at import time."""
    try:
        import streamlit as st

        secrets = st.secrets  # type: ignore[attr-defined]
        if name in secrets:
            return str(secrets[name]).strip()
    except Exception:  # noqa: BLE001 - secrets are optional in CLI/test contexts
        return ""
    return ""


def resolve_secret(env_var: str) -> tuple[str, str]:
    """Return (value, source) where source is 'env', 'secrets' or 'missing'."""
    value = (os.getenv(env_var) or "").strip()
    if value:
        return value, "env"
    secret = _streamlit_secret(env_var)
    if secret:
        return secret, "secrets"
    return "", "missing"


def mask_secret(value: str) -> str:
    if not value:
        return "not set"
    if len(value) <= 8:
        return "*" * len(value)
    return f"{value[:4]}...{value[-4:]}"


def key_statuses() -> list[KeyStatus]:
    statuses: list[KeyStatus] = []
    for name in (GEMINI_KEY_ENV, PSI_KEY_ENV, OPENAI_KEY_ENV):
        value, source = resolve_secret(name)
        statuses.append(
            KeyStatus(
                name=name.replace("_API_KEY", "").replace("_", " ").title(),
                env_var=name,
                present=bool(value),
                source=source,
                masked=mask_secret(value),
            )
        )
    return statuses


def assistant_available() -> bool:
    value, _ = resolve_secret(GEMINI_KEY_ENV)
    return bool(value)


def _trim_context(context: str) -> str:
    text = (context or "").strip()
    if len(text) <= _CONTEXT_LIMIT:
        return text
    return text[:_CONTEXT_LIMIT] + "\n...[context truncated]"


def ask(
    prompt: str,
    *,
    context: str = "",
    system: str = SYSTEM_PROMPT,
    temperature: float = 0.4,
    timeout: int = REQUEST_TIMEOUT_SECONDS,
) -> LLMAnswer:
    """Call Gemini. Returns ``ok=False`` instead of raising on any failure."""
    question = (prompt or "").strip()
    if not question:
        return LLMAnswer(text="", provider="gemini", model=GEMINI_MODEL, ok=False, error="Empty prompt.")

    api_key, source = resolve_secret(GEMINI_KEY_ENV)
    if not api_key:
        return LLMAnswer(
            text="",
            provider="gemini",
            model=GEMINI_MODEL,
            ok=False,
            error="No GEMINI_API_KEY configured.",
        )

    payload = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": f"Audit context:\n{_trim_context(context)}\n\nQuestion:\n{question}"
                        if context
                        else question
                    }
                ],
            }
        ],
        "generationConfig": {"temperature": temperature, "maxOutputTokens": 1200},
    }

    try:
        import requests

        response = requests.post(
            GEMINI_ENDPOINT.format(model=GEMINI_MODEL),
            params={"key": api_key},
            json=payload,
            timeout=timeout,
        )
    except Exception as exc:  # noqa: BLE001 - network stack differs per host
        return LLMAnswer(
            text="",
            provider="gemini",
            model=GEMINI_MODEL,
            ok=False,
            error=f"Request failed: {exc.__class__.__name__}",
        )

    if response.status_code != 200:
        detail = ""
        try:
            detail = str(response.json().get("error", {}).get("message", ""))[:200]
        except Exception:  # noqa: BLE001 - error body may not be JSON
            detail = response.text[:200]
        return LLMAnswer(
            text="",
            provider="gemini",
            model=GEMINI_MODEL,
            ok=False,
            error=f"Gemini returned HTTP {response.status_code}. {detail}".strip(),
        )

    try:
        data = response.json()
        candidates = data.get("candidates") or []
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        text = "\n".join(str(part.get("text", "")) for part in parts).strip()
    except Exception as exc:  # noqa: BLE001 - malformed payload
        return LLMAnswer(
            text="",
            provider="gemini",
            model=GEMINI_MODEL,
            ok=False,
            error=f"Unreadable response: {exc.__class__.__name__}",
        )

    if not text:
        return LLMAnswer(
            text="",
            provider="gemini",
            model=GEMINI_MODEL,
            ok=False,
            error="Gemini returned an empty candidate.",
        )

    return LLMAnswer(text=text, provider="gemini", model=GEMINI_MODEL, ok=True)


def _matched_sections(prompt: str) -> list[tuple[str, ...]]:
    text = (prompt or "").lower()
    matches: list[tuple[str, ...]] = []
    for triggers, body in _OFFLINE_PLAYBOOK:
        if any(trigger in text for trigger in triggers):
            matches.append(body)
    return matches


def audit_context(audit: AuditResult | None, limit: int = 6) -> str:
    """Compact, factual context string for the model (and for the prompt preview)."""
    if audit is None:
        return "No audit loaded."
    lines = [
        f"URL: {audit.facts.final_url or audit.url}",
        f"Score: {audit.score}/100 (grade {audit.grade}), source: {audit.source}",
        f"Target keyword: {audit.target_keyword or 'not set'}",
        "Category scores: " + ", ".join(f"{row.label} {row.earned}/{row.weight}" for row in audit.categories),
    ]
    actionable = [finding for finding in audit.findings if finding.is_actionable]
    for finding in actionable[:limit]:
        lines.append(f"- [{finding.severity}] {finding.title} ({finding.category}, -{finding.points} pts)")
    if audit.pagespeed is not None:
        lines.append(
            f"PageSpeed performance score: {audit.pagespeed.performance_score} (source {audit.pagespeed.source})"
        )
    return "\n".join(lines)


def offline_answer(prompt: str, *, audit: AuditResult | None = None) -> LLMAnswer:
    """Deterministic expert answer used when no key is configured or the call fails."""
    sections = _matched_sections(prompt)
    if not sections:
        sections = [_OFFLINE_PLAYBOOK[0][1], _OFFLINE_PLAYBOOK[2][1]]

    lines: list[str] = [
        "**Offline playbook** (no model call was made; guidance is generated from the app's rule set)."
    ]
    if audit is not None:
        worst = sorted(
            audit.categories,
            key=lambda row: row.earned / max(row.weight, 1),
        )[:2]
        lines.append(
            "Your lowest-weighted categories right now are "
            + ", ".join(f"{row.label} ({row.earned}/{row.weight})" for row in worst)
            + f", on an overall score of {audit.score}."
        )

    for index, body in enumerate(sections, start=1):
        lines.append(f"\n**Step {index}.**")
        lines.extend(f"- {point}" for point in body)

    actionable = [f for f in (audit.findings if audit else ()) if f.is_actionable]
    if actionable:
        lines.append("\n**Highest-leverage fixes from this audit**")
        for finding in actionable[:5]:
            lines.append(f"- {finding.title}: {finding.recommendation}")

    lines.append(
        "\n_Add `GEMINI_API_KEY` under Settings (or in `.streamlit/secrets.toml`) to replace this playbook "
        "with a live model answer._"
    )
    return LLMAnswer(
        text="\n".join(lines),
        provider="offline-playbook",
        model="rules-v1",
        ok=True,
        fallback_used=True,
    )


def health_check() -> dict[str, object]:
    """One-line status for the Settings page and the CI smoke script."""
    gemini, source = resolve_secret(GEMINI_KEY_ENV)
    status = {
        "gemini_configured": bool(gemini),
        "gemini_source": source,
        "model": GEMINI_MODEL,
    }
    if gemini:
        probe = ask("Reply with the single word: ok", temperature=0.0, timeout=15)
        status["live_ok"] = probe.ok
        status["live_error"] = probe.error
    else:
        status["live_ok"] = False
        status["live_error"] = "No key configured - offline playbook will be used."
    return status


def summarise_findings_for_prompt(findings, limit: int = 5) -> str:
    """Truncate a findings list into a prompt-safe bullet block."""
    rows = []
    for finding in list(findings)[:limit]:
        title = re.sub(r"\s+", " ", str(finding.title)).strip()
        rows.append(f"- {title} ({finding.severity}, -{finding.points} pts)")
    return "\n".join(rows)
