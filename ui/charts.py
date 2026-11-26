"""Chart builders.

Charts are Apache ECharts specs rendered by ``st.echarts_chart`` (Streamlit 1.67's
native chart surface) so the app ships without a plotting dependency. Every helper
returns a plain dict, which keeps them unit-testable without a Streamlit runtime.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

import streamlit as st

TEXT = "#64748B"
GRID = "rgba(148,163,184,.25)"
SERIES_COLORS = ("#0F766E", "#1D4ED8", "#7C3AED", "#D97706", "#DC2626", "#0284C7")

SEVERITY_HEX = {
    "critical": "#DC2626",
    "high": "#EA580C",
    "medium": "#D97706",
    "low": "#0284C7",
    "info": "#64748B",
}


def _base() -> dict:
    return {
        "backgroundColor": "transparent",
        "textStyle": {"fontFamily": "Inter, system-ui, sans-serif", "color": TEXT},
    }


def score_gauge(score: int, grade: str = "", color: str = "#0F766E") -> dict:
    return {
        **_base(),
        "series": [
            {
                "type": "gauge",
                "startAngle": 210,
                "endAngle": -30,
                "min": 0,
                "max": 100,
                "radius": "92%",
                "progress": {"show": True, "width": 14, "roundCap": True, "itemStyle": {"color": color}},
                "axisLine": {"lineStyle": {"width": 14, "color": [[1, GRID]]}},
                "axisTick": {"show": False},
                "splitLine": {"show": False},
                "axisLabel": {"show": False},
                "pointer": {"show": False},
                "anchor": {"show": False},
                "detail": {
                    "valueAnimation": True,
                    "fontSize": 34,
                    "fontWeight": 700,
                    "offsetCenter": [0, "-4%"],
                    "color": color,
                    "formatter": "{value}",
                },
                "title": {"show": bool(grade), "offsetCenter": [0, "26%"], "fontSize": 12, "color": TEXT},
                "data": [{"value": int(score), "name": f"grade {grade}" if grade else ""}],
            }
        ],
    }


def category_bars(rows: Sequence[dict]) -> dict:
    """rows: [{'Category': str, 'Earned': float, 'Weight': float}]"""
    labels = [str(row.get("Category", "")) for row in rows]
    earned = [float(row.get("Earned", 0)) for row in rows]
    weights = [float(row.get("Weight", 0)) for row in rows]
    return {
        **_base(),
        "grid": {"left": 96, "right": 28, "top": 10, "bottom": 24},
        "xAxis": {
            "type": "value",
            "max": max(weights) if weights else 25,
            "splitLine": {"lineStyle": {"color": GRID}},
            "axisLabel": {"color": TEXT},
        },
        "yAxis": {
            "type": "category",
            "data": labels,
            "inverse": True,
            "axisTick": {"show": False},
            "axisLine": {"show": False},
            "axisLabel": {"color": TEXT},
        },
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
        "series": [
            {
                "type": "bar",
                "name": "Weight",
                "data": weights,
                "barWidth": 14,
                "itemStyle": {"color": GRID, "borderRadius": 3},
                "silent": True,
                "z": 1,
            },
            {
                "type": "bar",
                "name": "Earned",
                "data": earned,
                "barWidth": 14,
                "barGap": "-100%",
                "itemStyle": {"color": "#0F766E", "borderRadius": 3},
                "label": {
                    "show": True,
                    "position": "right",
                    "color": TEXT,
                    "fontSize": 11,
                    "formatter": "{c}",
                },
                "z": 2,
            },
        ],
    }


def severity_donut(counts: dict[str, int]) -> dict:
    data = [
        {"name": key.title(), "value": int(value), "itemStyle": {"color": SEVERITY_HEX[key]}}
        for key, value in counts.items()
        if key in SEVERITY_HEX and int(value) > 0
    ]
    return {
        **_base(),
        "tooltip": {"trigger": "item"},
        "legend": {
            "bottom": 0,
            "icon": "circle",
            "itemWidth": 8,
            "itemHeight": 8,
            "textStyle": {"color": TEXT, "fontSize": 11},
        },
        "series": [
            {
                "type": "pie",
                "radius": ["52%", "76%"],
                "center": ["50%", "44%"],
                "avoidLabelOverlap": True,
                "padAngle": 2,
                "itemStyle": {"borderRadius": 4},
                "label": {"show": True, "formatter": "{c}", "color": TEXT, "fontSize": 11},
                "labelLine": {"show": False},
                "data": data,
            }
        ],
    }


def _axis_label(value: object) -> str:
    """Shorten ISO timestamps to 'MM-DD HH:MM' but keep any other label intact."""
    text = str(value or "")
    if "T" in text and len(text) >= 16:
        return text[5:16].replace("T", " ")
    return text[:16]


def history_line(points: Sequence[dict]) -> dict:
    """points: [{'created_at': iso, 'score': int}]"""
    labels = [_axis_label(point.get("created_at", "")) for point in points]
    values = [int(point.get("score", 0)) for point in points]
    return {
        **_base(),
        "grid": {"left": 42, "right": 20, "top": 18, "bottom": 42},
        "xAxis": {
            "type": "category",
            "data": labels,
            "axisLabel": {"color": TEXT, "fontSize": 10, "rotate": 30},
            "axisLine": {"lineStyle": {"color": GRID}},
        },
        "yAxis": {
            "type": "value",
            "min": 0,
            "max": 100,
            "splitLine": {"lineStyle": {"color": GRID}},
            "axisLabel": {"color": TEXT},
        },
        "tooltip": {"trigger": "axis"},
        "series": [
            {
                "type": "line",
                "data": values,
                "smooth": True,
                "symbolSize": 6,
                "lineStyle": {"width": 2, "color": "#0F766E"},
                "itemStyle": {"color": "#0F766E"},
                "areaStyle": {"color": "rgba(15,118,110,.14)"},
            }
        ],
    }


def volume_bars(rows: Sequence[dict], *, limit: int = 12) -> dict:
    """rows: [{'keyword': str, 'volume_band': str, 'difficulty': int}]"""
    sliced = list(rows)[:limit][::-1]
    labels = [str(row.get("keyword", ""))[:34] for row in sliced]
    scores = [max(1, 100 - int(row.get("difficulty", 50))) for row in sliced]
    return {
        **_base(),
        "grid": {"left": 148, "right": 26, "top": 10, "bottom": 24},
        "xAxis": {
            "type": "value",
            "max": 100,
            "splitLine": {"lineStyle": {"color": GRID}},
            "axisLabel": {"color": TEXT},
        },
        "yAxis": {
            "type": "category",
            "data": labels,
            "axisTick": {"show": False},
            "axisLine": {"show": False},
            "axisLabel": {"color": TEXT, "fontSize": 11},
        },
        "tooltip": {"trigger": "axis"},
        "series": [
            {
                "type": "bar",
                "data": scores,
                "barWidth": 12,
                "itemStyle": {"color": "#1D4ED8", "borderRadius": [0, 3, 3, 0]},
                "label": {"show": False},
            }
        ],
    }


def intent_pie(rows: Sequence[dict]) -> dict:
    data = []
    for row in rows:
        value = int(row.get("count", row.get("keywords", 0)) or 0)
        if value <= 0:
            continue
        data.append({"name": str(row.get("intent", "")).title(), "value": value})
    for index, item in enumerate(data):
        item["itemStyle"] = {"color": SERIES_COLORS[index % len(SERIES_COLORS)]}
    return {
        **_base(),
        "tooltip": {"trigger": "item"},
        "legend": {
            "bottom": 0,
            "icon": "circle",
            "itemWidth": 8,
            "itemHeight": 8,
            "textStyle": {"color": TEXT, "fontSize": 11},
        },
        "series": [
            {
                "type": "pie",
                "radius": "66%",
                "center": ["50%", "44%"],
                "itemStyle": {"borderRadius": 4},
                "label": {"show": False},
                "data": data,
            }
        ],
    }


def competitor_radar(yours: dict[str, float], rivals: dict[str, dict[str, float]]) -> dict:
    """Radar of category scores: yours vs up to four competitors."""
    indicators = [{"name": key.title(), "max": 100} for key in yours]
    series_data = [
        {
            "name": "You",
            "value": [round(value, 1) for value in yours.values()],
            "itemStyle": {"color": "#0F766E"},
        }
    ]
    for index, (name, scores) in enumerate(list(rivals.items())[:4], start=1):
        series_data.append(
            {
                "name": name,
                "value": [round(float(scores.get(key, 0)), 1) for key in yours],
                "itemStyle": {"color": SERIES_COLORS[index % len(SERIES_COLORS)]},
            }
        )
    return {
        **_base(),
        "tooltip": {"trigger": "item"},
        "legend": {
            "bottom": 0,
            "icon": "circle",
            "itemWidth": 8,
            "itemHeight": 8,
            "textStyle": {"color": TEXT, "fontSize": 11},
        },
        "radar": {
            "indicator": indicators,
            "center": ["50%", "44%"],
            "radius": "66%",
            "axisName": {"color": TEXT, "fontSize": 11},
            "splitLine": {"lineStyle": {"color": GRID}},
            "splitArea": {"areaStyle": {"color": ["transparent", "rgba(148,163,184,.06)"]}},
            "axisLine": {"lineStyle": {"color": GRID}},
        },
        "series": [{"type": "radar", "data": series_data, "areaStyle": {"opacity": 0.12}, "symbolSize": 4}],
    }


def anchor_bars(rows: Sequence[dict]) -> dict:
    """Anchor mix: current vs target share."""
    labels = [str(row.get("anchor_type", "")) for row in rows]
    current = [float(row.get("current_share", 0)) for row in rows]
    target = [float(row.get("target_share", 0)) for row in rows]
    return {
        **_base(),
        "grid": {"left": 130, "right": 26, "top": 26, "bottom": 24},
        "legend": {
            "top": 0,
            "icon": "circle",
            "itemWidth": 8,
            "itemHeight": 8,
            "textStyle": {"color": TEXT, "fontSize": 11},
        },
        "xAxis": {"type": "value", "splitLine": {"lineStyle": {"color": GRID}}, "axisLabel": {"color": TEXT}},
        "yAxis": {
            "type": "category",
            "data": labels,
            "axisTick": {"show": False},
            "axisLine": {"show": False},
            "axisLabel": {"color": TEXT, "fontSize": 11},
        },
        "tooltip": {"trigger": "axis"},
        "series": [
            {
                "name": "Current",
                "type": "bar",
                "data": current,
                "barWidth": 9,
                "itemStyle": {"color": "#0F766E", "borderRadius": 2},
            },
            {
                "name": "Target",
                "type": "bar",
                "data": target,
                "barWidth": 9,
                "itemStyle": {"color": "rgba(148,163,184,.6)", "borderRadius": 2},
            },
        ],
    }


def render(spec: dict, *, height: int = 260, alt: str) -> None:
    """Render an ECharts spec. ``alt`` is mandatory per the Streamlit a11y guide."""
    st.echarts_chart(spec=spec, height=height, alt=alt)


def render_many(items: Iterable[tuple[dict, str, int]]) -> None:
    for spec, alt, height in items:
        render(spec, height=height, alt=alt)
