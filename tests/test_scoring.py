"""Invariants for the 100-point scoring model.

A score of "82/100" only means something if the declared rule points add up to
exactly 100 and if every rule outcome maps to a predictable contribution, so
these tests pin all three layers: the rulebook weights, the rollup maths and the
grade bands.
"""

from __future__ import annotations

import pytest

from modules.auditor import (
    RULES,
    AuditContext,
    build_audit,
    category_point_totals,
    evaluate_rules,
    grade_for,
    normalise_score,
    score_findings,
)
from modules.config import (
    CATEGORY_ORDER,
    CATEGORY_WEIGHTS,
    GRADE_THRESHOLDS,
)
from modules.models import Finding, PageFacts, PageSpeedResult

KEYWORD = "seo audit"


def _finding(points: float, status: str, category: str = "technical") -> Finding:
    return Finding(
        rule_id=f"{category}-{points}-{status}",
        category=category,
        severity="high",
        title="Synthetic check",
        detail="detail",
        recommendation="fix it",
        points=points,
        status=status,
    )


@pytest.fixture
def perfect_pagespeed() -> PageSpeedResult:
    return PageSpeedResult(
        url="https://example.com/seo-audit",
        strategy="mobile",
        performance_score=98,
        metrics={"LCP": 1800.0, "CLS": 0.05, "INP": 150.0},
        source="psi",
    )


@pytest.fixture
def perfect_facts() -> PageFacts:
    """Every rule in the book should pass on this document."""
    return PageFacts(
        url="https://example.com/seo-audit",
        final_url="https://example.com/seo-audit",
        status_code=200,
        html_bytes=60_000,
        title="SEO audit for SaaS teams that ship weekly",
        meta_description=(
            "Run a technical and on-page SEO audit in one pass, then export the "
            "findings as JSON, CSV or a PDF for your team."
        ),
        canonical="https://example.com/seo-audit",
        lang="en",
        viewport="width=device-width, initial-scale=1",
        h1=("SEO audit for SaaS teams",),
        headings=((1, "SEO audit for SaaS teams"), (2, "What is checked"), (2, "How scoring works")),
        images=(("/img/dashboard.png", "Audit dashboard with category scores"),),
        links=(("/pricing", "Pricing"), ("/blog", "Blog"), ("#top", "Back to top")),
        jsonld_blocks=2,
        social_tags=3,
        landmarks=3,
        word_count=600,
        text_html_ratio=22.0,
        has_https=True,
        body_text="seo audit " + "copy about crawling and indexing " * 20 + "seo audit",
        source="live",
    )


@pytest.fixture
def full_context() -> AuditContext:
    return AuditContext(
        target_keyword=KEYWORD,
        robots_status="allowed",
        robots_note="200 OK",
        sitemap_available=True,
        sitemap_note="Sitemap declared in robots.txt",
    )


# ---------------------------------------------------------------------------
# The rulebook must add up to 100
# ---------------------------------------------------------------------------


def test_rule_points_match_declared_category_weights() -> None:
    totals = category_point_totals()
    assert totals == CATEGORY_WEIGHTS


def test_rule_points_total_exactly_one_hundred() -> None:
    assert sum(category_point_totals().values()) == 100
    assert sum(rule.points for rule in RULES) == 100


def test_every_rule_declares_positive_points_and_known_category() -> None:
    for rule in RULES:
        assert rule.points > 0, rule.rule_id
        assert rule.category in CATEGORY_WEIGHTS, rule.rule_id


def test_rule_ids_are_unique() -> None:
    ids = [rule.rule_id for rule in RULES]
    assert len(ids) == len(set(ids))


# ---------------------------------------------------------------------------
# Rollup maths
# ---------------------------------------------------------------------------


def test_all_pass_is_one_hundred() -> None:
    findings = tuple(_finding(rule.points, "pass", rule.category) for rule in RULES)
    assert normalise_score(findings) == 100


def test_all_fail_is_zero() -> None:
    findings = tuple(_finding(rule.points, "fail", rule.category) for rule in RULES)
    assert normalise_score(findings) == 0


def test_all_warn_lands_on_fifty() -> None:
    findings = tuple(_finding(rule.points, "warn", rule.category) for rule in RULES)
    assert normalise_score(findings) == 50


def test_skip_is_dropped_from_both_sides_of_the_fraction() -> None:
    passing = _finding(10, "pass")
    skipped = _finding(90, "skip")
    failing = _finding(10, "fail")

    assert normalise_score((passing, skipped)) == 100
    assert normalise_score((failing, skipped)) == 0


def test_no_measured_rules_scores_zero_instead_of_dividing_by_zero() -> None:
    assert normalise_score(()) == 0
    assert normalise_score((_finding(5, "skip"),)) == 0


def test_score_never_leaves_the_zero_to_hundred_band() -> None:
    mixed = (
        _finding(25, "fail", "technical"),
        _finding(25, "warn", "on_page"),
        _finding(20, "pass", "content"),
        _finding(15, "fail", "performance"),
        _finding(10, "skip", "accessibility"),
        _finding(5, "warn", "crawlability"),
    )
    score = normalise_score(mixed)
    assert 0 <= score <= 100


def test_category_scores_sum_to_the_normalised_total_when_nothing_is_skipped() -> None:
    findings = tuple(_finding(rule.points, "pass", rule.category) for rule in RULES)
    categories = score_findings(findings)
    assert [row.category for row in categories] == list(CATEGORY_ORDER)
    assert all(row.earned == row.weight for row in categories)
    assert sum(row.earned for row in categories) == 100


def test_failed_category_deducts_exactly_the_rule_points() -> None:
    findings = (
        _finding(8, "fail", "technical"),
        _finding(17, "pass", "technical"),
    )
    technical = next(row for row in score_findings(findings) if row.category == "technical")
    assert technical.weight == CATEGORY_WEIGHTS["technical"]
    assert technical.earned == CATEGORY_WEIGHTS["technical"] - 8
    assert technical.findings_total == 2
    assert technical.findings_failed == 1


# ---------------------------------------------------------------------------
# Grades and the assembled audit
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("score", "expected"),
    [(100, "A"), (90, "A"), (89, "B"), (80, "B"), (79, "C"), (70, "C"), (69, "D"), (60, "D"), (59, "F"), (0, "F")],
)
def test_grade_bands(score: int, expected: str) -> None:
    assert grade_for(score, GRADE_THRESHOLDS) == expected


def test_grade_thresholds_are_sorted_descending() -> None:
    minimums = [minimum for minimum, _grade in GRADE_THRESHOLDS]
    assert minimums == sorted(minimums, reverse=True)


def test_evaluate_rules_returns_one_finding_per_rule(
    perfect_facts: PageFacts, full_context: AuditContext
) -> None:
    findings = evaluate_rules(perfect_facts, full_context)
    assert len(findings) == len(RULES)
    assert {finding.rule_id for finding in findings} == {rule.rule_id for rule in RULES}
    assert {finding.status for finding in findings} <= {"pass", "warn", "fail", "skip"}


def test_clean_page_scores_one_hundred_and_grade_a(
    perfect_facts: PageFacts, full_context: AuditContext, perfect_pagespeed: PageSpeedResult
) -> None:
    audit = build_audit(
        perfect_facts,
        target_keyword=KEYWORD,
        context=full_context,
        pagespeed=perfect_pagespeed,
    )
    assert audit.score == 100
    assert audit.grade == "A"
    assert all(row.earned == row.weight for row in audit.categories)
    assert sum(row.earned for row in audit.categories) == audit.score
    assert not audit.failed_findings


def test_unmeasured_checks_do_not_inflate_or_punish_the_score(perfect_facts: PageFacts) -> None:
    """Without PageSpeed data or a keyword the skipped rules are neutral."""
    context = AuditContext(
        robots_status="allowed",
        robots_note="200 OK",
        sitemap_available=True,
        sitemap_note="Sitemap declared in robots.txt",
    )
    audit = build_audit(perfect_facts, context=context)

    skipped_ids = {finding.rule_id for finding in audit.findings if finding.status == "skip"}
    assert {"perf_lcp", "perf_cls", "perf_inp"} <= skipped_ids
    assert {"content_keyword_title", "content_keyword_h1"} <= skipped_ids
    assert not audit.failed_findings
    assert audit.score == 100


def test_unknown_crawl_signals_degrade_to_skip_not_to_a_penalty(perfect_facts: PageFacts) -> None:
    """A missing robots.txt answer is unmeasured; a missing sitemap is a warning."""
    audit = build_audit(perfect_facts)
    statuses = {finding.rule_id: finding.status for finding in audit.findings}

    assert statuses["crawl_robots"] == "skip"
    assert statuses["crawl_sitemap"] == "warn"
    assert audit.score == 99


def test_broken_page_scores_below_a_clean_page(
    perfect_facts: PageFacts, full_context: AuditContext
) -> None:
    broken = PageFacts(
        url="http://example.com/broken",
        final_url="http://example.com/broken",
        status_code=200,
        html_bytes=2_000_000,
    )
    broken_audit = build_audit(broken, target_keyword=KEYWORD, context=AuditContext(target_keyword=KEYWORD))
    clean_audit = build_audit(perfect_facts, target_keyword=KEYWORD, context=full_context)

    assert broken_audit.score < clean_audit.score
    assert 0 <= broken_audit.score <= 100
    assert broken_audit.grade in {"A", "B", "C", "D", "F"}
    assert broken_audit.failed_findings
