"""Central configuration for SEO Intelligence AI.

Everything the layers must agree on lives here: paths, the 100-point scoring
model, severity taxonomy, colour tokens and guard rails. The audit weights are
declared once and imported by the auditor, the scoring engine, the charts and
the report generator so they can never drift apart.
"""

from __future__ import annotations

import os
from pathlib import Path

APP_NAME = "SEO Intelligence AI"
APP_TAGLINE = "AI-powered website audit & growth intelligence"

AUTHOR_NAME = "Muhammad Hamid"
AUTHOR_GITHUB = "https://github.com/hamids-ai-automations"
AUTHOR_PORTFOLIO = "https://marvis.web.app"
REPO_URL = "https://github.com/hamids-ai-automations/seo-intelligence-ai"
APP_VERSION = "1.0.0"

REPO_ROOT = Path(__file__).resolve().parent.parent

# Local runtime data. Override with SEOINTEL_DATA_DIR / SEOINTEL_DB so tests and
# the CI smoke run never touch a developer's real database.
DATA_DIR = Path(os.getenv("SEOINTEL_DATA_DIR", REPO_ROOT / "data"))
DB_PATH = Path(os.getenv("SEOINTEL_DB", DATA_DIR / "seo_intelligence.db"))

# ---------------------------------------------------------------------------
# Scoring model (100 points)
# ---------------------------------------------------------------------------

CATEGORY_WEIGHTS: dict[str, int] = {
    "technical": 25,
    "on_page": 25,
    "content": 20,
    "performance": 15,
    "accessibility": 10,
    "crawlability": 5,
}

CATEGORY_LABELS: dict[str, str] = {
    "technical": "Technical SEO",
    "on_page": "On-page",
    "content": "Content",
    "performance": "Performance",
    "accessibility": "Accessibility",
    "crawlability": "Crawlability",
}

CATEGORY_ICONS: dict[str, str] = {
    "technical": ":material/settings_suggest:",
    "on_page": ":material/title:",
    "content": ":material/article:",
    "performance": ":material/speed:",
    "accessibility": ":material/accessibility_new:",
    "crawlability": ":material/travel_explore:",
}

CATEGORY_ORDER: tuple[str, ...] = (
    "technical",
    "on_page",
    "content",
    "performance",
    "accessibility",
    "crawlability",
)

# ---------------------------------------------------------------------------
# Severity taxonomy
# ---------------------------------------------------------------------------

SEVERITY_ORDER: tuple[str, ...] = ("critical", "high", "medium", "low", "info")

SEVERITY_LABELS: dict[str, str] = {
    "critical": "Critical",
    "high": "High",
    "medium": "Medium",
    "low": "Low",
    "info": "Info",
}

SEVERITY_ICONS: dict[str, str] = {
    "critical": ":material/dangerous:",
    "high": ":material/error:",
    "medium": ":material/warning:",
    "low": ":material/info:",
    "info": ":material/label:",
}

# Semantic colours with an explicit light/dark variant so contrast stays above
# 4.5:1 in both modes instead of relying on the theme's categorical palette.
SEVERITY_COLORS: dict[str, dict[str, str]] = {
    "critical": {"light": "#7F1D1D", "dark": "#FCA5A5"},
    "high": {"light": "#C2410C", "dark": "#FB923C"},
    "medium": {"light": "#B45309", "dark": "#FBBF24"},
    "low": {"light": "#0369A1", "dark": "#38BDF8"},
    "info": {"light": "#475569", "dark": "#94A3B8"},
}

# Grade bands mirror the score bands used by the dashboard gauge.
GRADE_THRESHOLDS: tuple[tuple[int, str], ...] = (
    (90, "A"),
    (80, "B"),
    (70, "C"),
    (60, "D"),
    (0, "F"),
)

GRADE_DESCRIPTIONS: dict[str, str] = {
    "A": "Excellent — technical foundations and content are in good shape.",
    "B": "Good — a handful of fixable gaps, nothing structural.",
    "C": "Fair — visible ranking friction; work the priority list top-down.",
    "D": "Weak — several high-impact issues competing for attention.",
    "F": "Critical — crawl or indexation risk. Fix blockers before content work.",
}

# ---------------------------------------------------------------------------
# Guard rails for the fetcher
# ---------------------------------------------------------------------------

MAX_FETCH_BYTES = 2 * 1024 * 1024  # 2 MB of HTML is a generous ceiling.
FETCH_TIMEOUT_SECONDS = 12
FETCH_USER_AGENT = "Mozilla/5.0 (compatible; SEOIntelligenceAI/1.0; +https://github.com/hamids-ai-automations/seo-intelligence-ai)"
ALLOWED_SCHEMES: tuple[str, ...] = ("http", "https")

# Metrics emitted by the PageSpeed Insights API that the UI charts.
PSI_METRICS: tuple[str, ...] = ("LCP", "CLS", "INP", "FCP", "TTFB", "TBT")

PSI_THRESHOLDS: dict[str, tuple[float, float]] = {
    # metric: (good_upper_bound, needs_improvement_upper_bound)
    "LCP": (2500.0, 4000.0),  # milliseconds
    "CLS": (0.1, 0.25),  # unitless
    "INP": (200.0, 500.0),  # milliseconds
    "FCP": (1800.0, 3000.0),  # milliseconds
    "TTFB": (800.0, 1800.0),  # milliseconds
    "TBT": (200.0, 600.0),  # milliseconds
}

PSI_METRIC_LABELS: dict[str, str] = {
    "LCP": "Largest Contentful Paint",
    "CLS": "Cumulative Layout Shift",
    "INP": "Interaction to Next Paint",
    "FCP": "First Contentful Paint",
    "TTFB": "Time to First Byte",
    "TBT": "Total Blocking Time",
}

PSI_METRIC_UNITS: dict[str, str] = {
    "LCP": "ms",
    "CLS": "",
    "INP": "ms",
    "FCP": "ms",
    "TTFB": "ms",
    "TBT": "ms",
}

# ---------------------------------------------------------------------------
# Keyword intelligence
# ---------------------------------------------------------------------------

SEARCH_INTENTS: tuple[str, ...] = ("informational", "commercial", "transactional", "navigational")

INTENT_LABELS: dict[str, str] = {
    "informational": "Informational",
    "commercial": "Commercial",
    "transactional": "Transactional",
    "navigational": "Navigational",
}

DIFFICULTY_BANDS: tuple[tuple[int, str], ...] = (
    (75, "very hard"),
    (55, "hard"),
    (35, "moderate"),
    (15, "easy"),
    (0, "very easy"),
)

SUPPORTED_LANGUAGES: tuple[str, ...] = (
    "English",
    "Spanish",
    "German",
    "French",
    "Portuguese",
    "Urdu",
    "Arabic",
    "Hindi",
)

SUPPORTED_MARKETS: tuple[str, ...] = (
    "United States",
    "United Kingdom",
    "Germany",
    "Pakistan",
    "India",
    "United Arab Emirates",
    "Canada",
    "Australia",
)

# ---------------------------------------------------------------------------
# Content intelligence
# ---------------------------------------------------------------------------

TITLE_MIN = 30
TITLE_MAX = 60
META_MIN = 70
META_MAX = 160
CONTENT_MIN_WORDS = 600
TEXT_HTML_RATIO_TARGET = 15.0  # percent

# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------

REPORT_DIR = Path(os.getenv("SEOINTEL_REPORT_DIR", REPO_ROOT / "reports"))
SUPPORTED_EXPORTS: tuple[str, ...] = ("pdf", "csv", "json")
