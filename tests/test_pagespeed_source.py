"""Provenance labels for PageSpeed data.

Regression test for the confirmed bug where the PageSpeed page compared
``result.source == "api"`` while the module labels API results ``"psi"``, so a
real measurement rendered as "Heuristic". The comparison now lives in one place.
"""

from __future__ import annotations

from modules.models import PageSpeedResult
from modules.pagespeed import is_measured, source_label, staleness_hint


def _result(source: str) -> PageSpeedResult:
    return PageSpeedResult(
        url="https://example.com/",
        strategy="mobile",
        performance_score=91,
        metrics={"LCP": 1900.0, "CLS": 0.04, "INP": 120.0},
        source=source,
    )


def test_api_results_are_reported_as_measured() -> None:
    result = _result("psi")
    assert is_measured(result) is True
    assert source_label(result) == "API"
    assert "measured by PageSpeed Insights" in staleness_hint(result)


def test_offline_estimates_are_reported_as_heuristic() -> None:
    result = _result("estimate")
    assert is_measured(result) is False
    assert source_label(result) == "Heuristic"
    assert "estimated offline" in staleness_hint(result)


def test_missing_result_has_no_label_leakage() -> None:
    assert is_measured(None) is False
    assert source_label(None) == "None"


def test_legacy_api_literal_is_not_treated_as_a_measurement() -> None:
    """The old buggy literal must stay unrecognised, not silently pass."""
    assert is_measured(_result("api")) is False
