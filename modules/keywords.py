"""Keyword intelligence.

Offline-first by design: every suggestion is produced by a deterministic modifier
model seeded from the seed keyword, so the same seed always yields the same plan
(useful for tests and for screenshots). When a Gemini key is configured the AI
Assistant page can enrich the plan, but the core keyword table never depends on a
network call.

Volume, difficulty and CPC are *modelled* bands, not scraped metrics — the UI and
every export label them as such so nobody mistakes them for Ahrefs data.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import replace

from modules.config import DIFFICULTY_BANDS, SUPPORTED_MARKETS
from modules.models import KeywordIdea, KeywordPlan

# modifier -> (intent, cluster label)
_MODIFIERS: tuple[tuple[str, str, str], ...] = (
    ("best {seed}", "commercial", "Commercial"),
    ("{seed} pricing", "commercial", "Commercial"),
    ("buy {seed} online", "transactional", "Transactional"),
    ("{seed} reviews", "commercial", "Comparison"),
    ("{seed} vs alternatives", "commercial", "Comparison"),
    ("cheap {seed}", "transactional", "Transactional"),
    ("{seed} for small business", "commercial", "Segment"),
    ("enterprise {seed}", "commercial", "Segment"),
    ("{seed} agency", "commercial", "Segment"),
    ("{seed} services", "transactional", "Segment"),
    ("{seed} near me", "transactional", "Local"),
    ("{seed} in {market}", "transactional", "Local"),
    ("how to choose {seed}", "informational", "How-to"),
    ("what is {seed}", "informational", "Education"),
    ("{seed} guide", "informational", "Education"),
    ("{seed} checklist", "informational", "Education"),
    ("{seed} template", "informational", "Education"),
    ("{seed} examples", "informational", "Education"),
    ("{seed} tools", "commercial", "Tools"),
    ("free {seed} tools", "commercial", "Tools"),
    ("{seed} for beginners", "informational", "Education"),
    ("{seed} mistakes", "informational", "Education"),
    ("{seed} audit", "commercial", "Tools"),
    ("{seed} consultant", "transactional", "Segment"),
    ("{seed} 2026", "informational", "Freshness"),
    ("{seed} roi", "commercial", "Commercial"),
    ("is {seed} worth it", "commercial", "Commercial"),
    ("{seed} alternatives", "commercial", "Comparison"),
)

_STOPWORDS = {"the", "and", "for", "with", "your", "our", "a", "of", "to", "in", "on"}

_INTENT_HINTS: tuple[tuple[tuple[str, ...], str], ...] = (
    (
        ("buy", "price", "pricing", "cost", "quote", "hire", "near me", "discount", "coupon", "order"),
        "transactional",
    ),
    (("best", "review", "vs", "compare", "alternative", "top", "cheap", "worth", "roi"), "commercial"),
    (
        ("how", "what", "why", "guide", "tutorial", "checklist", "template", "example", "learn"),
        "informational",
    ),
    (("login", "sign in", "download", "app", "official", "dashboard"), "navigational"),
)


def _stable_int(seed_text: str, salt: str = "") -> int:
    digest = hashlib.sha256(f"{seed_text}|{salt}".encode()).hexdigest()
    return int(digest[:12], 16)


def normalize_seed(seed: str) -> str:
    """Lower-case, collapse whitespace and strip trailing punctuation."""
    cleaned = re.sub(r"\s+", " ", seed or "").strip().lower()
    return cleaned.strip(" ,.;:!?")


def intent_for(keyword: str) -> str:
    """Classify intent with a transparent keyword-rules pass."""
    text = normalize_seed(keyword)
    for hints, intent in _INTENT_HINTS:
        if any(hint in text for hint in hints):
            return intent
    return "informational" if len(text.split()) >= 4 else "commercial"


def difficulty_for(keyword: str) -> int:
    """0-100 modelled difficulty: head terms score high, long tail scores low."""
    text = normalize_seed(keyword)
    words = [w for w in text.split() if w not in _STOPWORDS]
    base = max(12, 78 - 9 * max(len(words) - 1, 0))
    if any(token in text for token in ("best", "pricing", "buy", "agency", "services")):
        base += 12
    if any(token in text for token in ("near me", "for beginners", "checklist", "template")):
        base -= 8
    jitter = _stable_int(text, "difficulty") % 11 - 5
    return max(5, min(96, base + jitter))


def difficulty_band(score: int) -> str:
    """Map a 0-100 difficulty onto the shared band labels (descending thresholds)."""
    for minimum, label in DIFFICULTY_BANDS:
        if score >= minimum:
            return label
    return DIFFICULTY_BANDS[-1][1]


def monthly_volume(keyword: str) -> int:
    """Modelled monthly search volume; head terms draw from a wider distribution."""
    text = normalize_seed(keyword)
    words = max(len(text.split()), 1)
    ceiling = 40000 // (2 ** min(words - 1, 5))
    raw = _stable_int(text, "volume") % max(ceiling, 40)
    floor = 40
    return max(floor, raw)


def volume_band(volume: int) -> str:
    if volume >= 10000:
        return "10k+"
    if volume >= 3000:
        return "3k-10k"
    if volume >= 800:
        return "800-3k"
    if volume >= 200:
        return "200-800"
    return "<200"


def cpc_band(keyword: str) -> str:
    text = normalize_seed(keyword)
    if any(t in text for t in ("buy", "pricing", "agency", "services", "consultant", "hire")):
        index = 3
    elif any(t in text for t in ("best", "review", "vs", "compare")):
        index = 2
    elif any(t in text for t in ("how", "what", "guide", "template")):
        index = 0
    else:
        index = 1
    bands = ("$0-1", "$1-3", "$3-7", "$7+")
    return bands[index]


def opportunity_score(idea: KeywordIdea) -> float:
    """Traffic upside divided by difficulty; higher is a better first target."""
    volume = _volume_midpoint(idea.volume_band)
    return round(volume / max(idea.difficulty, 5), 2)


def _volume_midpoint(band: str) -> int:
    return {
        "10k+": 14000,
        "3k-10k": 5000,
        "800-3k": 1600,
        "200-800": 420,
        "<200": 90,
    }.get(band, 100)


def _rationale(keyword: str, intent: str, cluster: str, difficulty: int) -> str:
    if intent == "transactional":
        return f"Bottom-funnel phrasing in the {cluster.lower()} cluster; difficulty {difficulty} makes it worth a dedicated landing page."
    if intent == "commercial":
        return f"Comparison-style demand in the {cluster.lower()} cluster; answer it with proof, pricing context and a clear CTA."
    if intent == "navigational":
        return "Navigational phrasing; useful for brand defence rather than acquisition."
    return f"Top-funnel educational demand in the {cluster.lower()} cluster; publish as a guide and link down to a commercial page."


def generate_ideas(
    seed: str,
    *,
    market: str = "Global",
    language: str = "English",
    niche: str = "",
    limit: int = 28,
) -> tuple[KeywordIdea, ...]:
    """Build a deterministic idea set: modifiers, niche blends and the seed itself."""
    base = normalize_seed(seed)
    if not base:
        return ()

    market_label = market if market in SUPPORTED_MARKETS else "Global"
    candidates: list[tuple[str, str, str]] = []
    for template, intent, cluster in _MODIFIERS:
        phrase = template.format(seed=base, market="" if market_label == "Global" else market_label)
        phrase = re.sub(r"\s+", " ", phrase).strip()
        candidates.append((phrase, intent, cluster))

    if niche.strip():
        niche_clean = normalize_seed(niche)
        candidates.insert(0, (f"{base} for {niche_clean}", "commercial", "Niche"))
        candidates.insert(1, (f"{niche_clean} {base} guide", "informational", "Niche"))

    candidates.insert(0, (base, intent_for(base), "Head"))
    if language.lower() != "english":
        candidates.insert(2, (f"{base} {language.lower()}", "informational", "Locale"))

    seen: set[str] = set()
    ideas: list[KeywordIdea] = []
    for phrase, declared_intent, cluster in candidates:
        if phrase in seen:
            continue
        seen.add(phrase)
        intent = declared_intent or intent_for(phrase)
        difficulty = difficulty_for(phrase)
        volume = monthly_volume(phrase)
        ideas.append(
            KeywordIdea(
                keyword=phrase,
                intent=intent,
                difficulty=difficulty,
                volume_band=volume_band(volume),
                cpc_band=cpc_band(phrase),
                cluster=cluster,
                rationale=_rationale(phrase, intent, cluster, difficulty),
            )
        )
        if len(ideas) >= limit:
            break

    return tuple(ideas)


def build_plan(
    seed: str,
    *,
    market: str = "Global",
    language: str = "English",
    niche: str = "",
    limit: int = 28,
    source: str = "heuristic",
) -> KeywordPlan:
    ideas = generate_ideas(seed, market=market, language=language, niche=niche, limit=limit)
    return KeywordPlan(
        seed=normalize_seed(seed),
        market=market,
        language=language,
        niche=niche,
        ideas=ideas,
        source=source,
    )


def prioritised(plan: KeywordPlan) -> list[KeywordIdea]:
    """Quick wins first: high opportunity, then low difficulty."""
    return sorted(
        plan.ideas,
        key=lambda idea: (opportunity_score(idea), -idea.difficulty),
        reverse=True,
    )


def cluster_rollup(plan: KeywordPlan) -> list[dict[str, object]]:
    rows: dict[str, dict[str, object]] = {}
    for idea in plan.ideas:
        row = rows.setdefault(
            idea.cluster,
            {"cluster": idea.cluster, "keywords": 0, "avg_difficulty": 0.0, "modelled_volume": 0},
        )
        row["keywords"] = int(row["keywords"]) + 1
        row["avg_difficulty"] = round(
            (float(row["avg_difficulty"]) * (int(row["keywords"]) - 1) + idea.difficulty)
            / int(row["keywords"]),
            1,
        )
        row["modelled_volume"] = int(row["modelled_volume"]) + _volume_midpoint(idea.volume_band)
    return sorted(rows.values(), key=lambda r: int(r["modelled_volume"]), reverse=True)


def plan_rows(plan: KeywordPlan) -> list[dict[str, object]]:
    """Flatten a plan for st.dataframe (keeps table logic out of the page)."""
    rows: list[dict[str, object]] = []
    for idea in plan.ideas:
        rows.append(
            {
                "keyword": idea.keyword,
                "intent": idea.intent,
                "cluster": idea.cluster,
                "difficulty": idea.difficulty,
                "difficulty_band": difficulty_band(idea.difficulty),
                "volume_band": idea.volume_band,
                "cpc_band": idea.cpc_band,
                "opportunity": opportunity_score(idea),
                "rationale": idea.rationale,
            }
        )
    return rows


def intent_mix(plan: KeywordPlan) -> list[dict[str, object]]:
    counts: dict[str, int] = {}
    for idea in plan.ideas:
        counts[idea.intent] = counts.get(idea.intent, 0) + 1
    return [
        {"intent": intent, "keywords": count}
        for intent, count in sorted(counts.items(), key=lambda kv: -kv[1])
    ]


def with_ai_source(plan: KeywordPlan, source: str) -> KeywordPlan:
    return replace(plan, source=source)


def brief_seed_keyword(plan: KeywordPlan) -> str:
    """The head keyword a content brief should target."""
    if not plan.ideas:
        return plan.seed
    heads = [idea for idea in plan.ideas if idea.cluster == "Head"]
    return heads[0].keyword if heads else plan.ideas[0].keyword


def secondary_keywords(plan: KeywordPlan, limit: int = 6) -> list[str]:
    picked = [idea.keyword for idea in prioritised(plan) if idea.cluster != "Head"]
    return picked[:limit]
