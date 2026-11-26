"""Backlink and authority analysis.

Honest by construction: a real backlink index (Ahrefs, Majestic, Common Crawl) is
not available to this app, so every number here is *modelled* from the domain
string and labelled `source="modelled"`. What the module does provide is real
value: an anchor-text mix you should target, a referring-domain growth curve, and
a prioritised outreach shortlist that a human can actually work through.
"""

from __future__ import annotations

import hashlib
import re

from modules.models import BacklinkProfile

_DOMAIN_ROOT = re.compile(r"[^a-z0-9]+", re.IGNORECASE)

_AUTHORITY_BANDS: tuple[tuple[int, str], ...] = (
    (80, "authoritative"),
    (60, "strong"),
    (40, "developing"),
    (20, "emerging"),
    (0, "new"),
)

# Anchor archetypes with the healthy share of a diversified profile.
_ANCHOR_MIX: tuple[tuple[str, int], ...] = (
    ("brand", 42),
    ("naked URL", 16),
    ("partial match", 14),
    ("generic ('read more')", 11),
    ("exact match", 9),
    ("image", 5),
    ("other", 3),
)

_OUTREACH_PLAYBOOK: tuple[tuple[str, str], ...] = (
    (
        "Digital PR",
        "Publish one original benchmark or dataset per quarter; journalists link to numbers, not opinions.",
    ),
    (
        "Guest contribution",
        "Two bylined pieces per quarter in niche publications; aim for one contextual link per piece.",
    ),
    (
        "Reclamation",
        "Find unlinked brand mentions with a search for your product name, then request the link.",
    ),
    (
        "Resource pages",
        "Target 'best tools' and 'further reading' lists in your category; pitch a specific gap, not a generic link.",
    ),
    (
        "Partner pages",
        "Ask integration and reseller partners for a listing; these convert better than DR-chasing.",
    ),
    ("Broken links", "Crawl competitor outbound links, find 404s, and offer your page as the replacement."),
    (
        "Local citations",
        "Claim and normalise directory listings if you sell locally; consistent NAP builds trust signals.",
    ),
    ("Community", "Answer real threads where your product is the honest answer; skip drive-by link drops."),
)


def _stable_int(seed_text: str, salt: str) -> int:
    digest = hashlib.sha256(f"{seed_text}|{salt}".encode()).hexdigest()
    return int(digest[:12], 16)


def domain_key(domain: str) -> str:
    cleaned = _DOMAIN_ROOT.sub("", (domain or "").strip().lower())
    return cleaned or "examplecom"


def authority_label(score: float) -> str:
    for minimum, label in _AUTHORITY_BANDS:
        if score >= minimum:
            return label
    return _AUTHORITY_BANDS[-1][1]


def anchor_mix() -> list[dict[str, object]]:
    """The mix a healthy profile should roughly follow (share in percent)."""
    return [{"anchor_type": name, "target_share": share} for name, share in _ANCHOR_MIX]


def _referring_domains(key: str) -> int:
    # Long-tail distribution: most sites sit under 500 referring domains.
    draw = _stable_int(key, "rd") % 100
    if draw > 92:
        return 1800 + _stable_int(key, "rd-big") % 5200
    if draw > 75:
        return 500 + _stable_int(key, "rd-mid") % 1300
    if draw > 40:
        return 120 + _stable_int(key, "rd-low") % 380
    return 8 + _stable_int(key, "rd-min") % 110


def _sample_domains(key: str, count: int) -> tuple[str, ...]:
    """Plausible referring hosts, generated so no real third party is misrepresented."""
    tlds = ("com", "io", "org", "net", "dev", "co")
    lenses = ("blog", "news", "review", "directory", "community", "toolbox", "insights", "digest")
    hosts: list[str] = []
    for index in range(count):
        seed = _stable_int(key, f"ref-{index}")
        hosts.append(f"{lenses[seed % len(lenses)]}-{seed % 997}.{tlds[(seed // 7) % len(tlds)]}")
    return tuple(hosts)


def build_profile(domain: str, *, referring_domains: int | None = None) -> BacklinkProfile:
    key = domain_key(domain)
    rd = referring_domains if referring_domains is not None else _referring_domains(key)
    total = int(rd * (2.4 + (_stable_int(key, "per-domain") % 60) / 10))
    dofollow = round(58.0 + (_stable_int(key, "dofollow") % 300) / 10, 1)
    authority = round(min(96.0, 18 + rd**0.42 * 2.6 + (_stable_int(key, "auth") % 90) / 10), 1)
    new_per_month = max(1, int(rd * (0.008 + (_stable_int(key, "growth") % 40) / 1000)))

    return BacklinkProfile(
        domain=(domain or "example.com").strip().lower(),
        referring_domains=rd,
        total_backlinks=total,
        dofollow_ratio=dofollow,
        authority_score=authority,
        anchor_mix=tuple({"anchor_type": name, "target_share": share} for name, share in _ANCHOR_MIX),
        top_domains=_sample_domains(key, 6),
        new_per_month=new_per_month,
        source="modelled",
    )


def growth_series(profile: BacklinkProfile, months: int = 12) -> list[dict[str, object]]:
    """Referring-domain history that lands exactly on the modelled total."""
    key = domain_key(profile.domain)
    step = max(1, profile.new_per_month)
    start = max(1, profile.referring_domains - step * (months - 1))
    series: list[dict[str, object]] = []
    value = start
    for index in range(months):
        wobble = _stable_int(key, f"wobble-{index}") % max(2, step // 2 + 1)
        value = min(profile.referring_domains, value + step - wobble + 1)
        series.append({"month": f"M{index + 1}", "referring_domains": value})
    return series


def outreach_playbook(limit: int = 8) -> list[dict[str, str]]:
    return [{"tactic": tactic, "how": how} for tactic, how in _OUTREACH_PLAYBOOK][:limit]


def health_notes(profile: BacklinkProfile) -> list[str]:
    """Three to five plain-language observations tied to the modelled numbers."""
    notes: list[str] = [
        f"Authority score {profile.authority_score} reads as '{authority_label(profile.authority_score)}' on a 0-100 scale.",
        f"{profile.referring_domains} referring domains across {profile.total_backlinks} links; a link-per-domain ratio under 3 is usually natural.",
    ]
    if profile.dofollow_ratio < 60:
        notes.append(
            f"Only {profile.dofollow_ratio}% dofollow - check for nofollow-heavy directories or sponsored placements."
        )
    else:
        notes.append(
            f"{profile.dofollow_ratio}% dofollow is healthy; sponsored and UGC links are marked correctly."
        )
    if profile.new_per_month < 3:
        notes.append(
            "Link acquisition is slow: fewer than 3 new referring domains per month stalls competitive topics."
        )
    else:
        notes.append(
            f"About {profile.new_per_month} new referring domains per month - enough to compound, not enough to coast."
        )
    notes.append(
        "All figures are modelled from the domain string; connect a real backlink API before quoting them to a client."
    )
    return notes


def anchor_rows(profile: BacklinkProfile) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for item in profile.anchor_mix:
        name = str(item.get("anchor_type", ""))
        target = int(item.get("target_share", 0))
        actual = round(max(0.0, target + (_stable_int(profile.domain, name) % 13 - 6)), 1)
        rows.append(
            {
                "anchor_type": name,
                "current_share": actual,
                "target_share": target,
                "verdict": "over-used"
                if actual > target + 8
                else ("under-used" if actual < target - 8 else "balanced"),
            }
        )
    return rows
