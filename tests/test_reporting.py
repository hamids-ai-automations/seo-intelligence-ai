"""Report export tests: JSON, CSV and PDF must describe the same audit.

Every exporter is generated from ``build_payload``/the same ``AuditResult``, so a
number in the PDF can never disagree with the JSON it was exported next to.
These tests pin that agreement plus the encoding quirks (BOM for Excel, Latin-1
transliteration for the PDF fonts).
"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from modules.auditor import AuditContext, build_audit
from modules.config import APP_NAME, CATEGORY_ORDER, SUPPORTED_EXPORTS
from modules.models import AuditResult, PageFacts
from modules.reporting import (
    build_payload,
    safe_filename,
    to_csv_bytes,
    to_json_bytes,
    to_pdf_bytes,
    write_report_files,
)


@pytest.fixture
def audit(parsed_fixture: PageFacts) -> AuditResult:
    return build_audit(
        parsed_fixture,
        target_keyword="seo audits",
        context=AuditContext(
            target_keyword="seo audits",
            robots_status="allowed",
            robots_note="200 OK",
            sitemap_available=False,
            sitemap_note="/sitemap.xml returned 404",
        ),
    )


@pytest.fixture
def unicode_audit(parsed_fixture: PageFacts) -> AuditResult:
    """Facts carrying characters outside Latin-1, which the PDF must survive."""
    spicy = replace(
        parsed_fixture,
        title="SEO - análisis técnico 中文 título",
        meta_description="Auditoría técnica con métricas 中文 descripción",
    )
    return build_audit(spicy, target_keyword="análisis")


# ---------------------------------------------------------------------------
# Payload contract
# ---------------------------------------------------------------------------


def test_payload_mirrors_the_audit(audit: AuditResult) -> None:
    payload = build_payload(audit)

    assert payload["app"] == {"name": APP_NAME, "version": payload["app"]["version"]}
    assert payload["url"] == audit.url
    assert payload["final_url"] == audit.facts.final_url
    assert payload["score"] == audit.score
    assert payload["grade"] == audit.grade
    assert payload["target_keyword"] == audit.target_keyword
    assert len(payload["findings"]) == len(audit.findings)
    assert [row["category"] for row in payload["categories"]] == list(CATEGORY_ORDER)


def test_payload_summary_counts_only_actionable_findings(audit: AuditResult) -> None:
    summary = build_payload(audit)["summary"]
    actionable = [finding for finding in audit.findings if finding.status != "pass"]

    assert summary["passed"] == len(audit.findings) - len(actionable)
    assert sum(value for key, value in summary.items() if key != "passed") == len(actionable)


def test_payload_page_facts_expose_the_documented_fields(audit: AuditResult) -> None:
    facts = build_payload(audit)["page_facts"]
    for key in ("status_code", "title", "meta_description", "canonical", "word_count", "html_bytes"):
        assert key in facts
    assert facts["h1_count"] == len(audit.facts.h1)


def test_payload_pagespeed_is_null_when_not_measured(audit: AuditResult) -> None:
    assert audit.pagespeed is None
    assert build_payload(audit)["pagespeed"] is None


# ---------------------------------------------------------------------------
# Individual exporters
# ---------------------------------------------------------------------------


def test_json_export_round_trips(audit: AuditResult) -> None:
    raw = to_json_bytes(audit)
    assert raw

    payload = json.loads(raw.decode("utf-8"))
    assert payload["score"] == audit.score
    assert len(payload["findings"]) == len(audit.findings)
    assert payload["findings"][0]["rule_id"] == audit.findings[0].rule_id


def test_csv_export_has_a_header_and_one_row_per_finding(audit: AuditResult) -> None:
    raw = to_csv_bytes(audit)
    assert raw.startswith(b"\xef\xbb\xbf"), "CSV must keep the UTF-8 BOM for Excel"

    text = raw.decode("utf-8-sig")
    lines = [line for line in text.splitlines() if line.strip()]

    assert lines[0].startswith("rule_id,category,severity,status,title")
    assert len(lines) == len(audit.findings) + 1
    assert audit.findings[0].rule_id in text


def test_csv_export_quotes_embedded_commas(audit: AuditResult) -> None:
    text = to_csv_bytes(audit).decode("utf-8-sig")
    assert text.count('"') % 2 == 0, "unbalanced quotes mean a cell was not escaped"


def test_pdf_export_produces_a_real_pdf(audit: AuditResult) -> None:
    raw = to_pdf_bytes(audit)
    assert raw.startswith(b"%PDF")
    assert raw.rstrip().endswith(b"%%EOF")
    assert len(raw) > 2_000


def test_pdf_export_survives_non_latin_characters(unicode_audit: AuditResult) -> None:
    raw = to_pdf_bytes(unicode_audit)
    assert raw.startswith(b"%PDF")


def test_supported_exports_are_all_implemented() -> None:
    assert set(SUPPORTED_EXPORTS) == {"pdf", "csv", "json"}


# ---------------------------------------------------------------------------
# Writing to disk
# ---------------------------------------------------------------------------


def test_write_report_files_creates_one_file_per_format(audit: AuditResult, tmp_path: Path) -> None:
    paths = write_report_files(audit, tmp_path)

    assert set(paths) == set(SUPPORTED_EXPORTS)
    for fmt, path in paths.items():
        assert path.exists(), fmt
        assert path.stat().st_size > 0, fmt
        assert path.suffix == f".{fmt}"
        assert path.parent == tmp_path

    payload = json.loads(paths["json"].read_text(encoding="utf-8"))
    assert payload["score"] == audit.score


def test_write_report_files_shares_one_basename(audit: AuditResult, tmp_path: Path) -> None:
    paths = write_report_files(audit, tmp_path)
    stems = {path.stem for path in paths.values()}
    assert len(stems) == 1


@pytest.mark.parametrize(
    ("url", "expected_prefix"),
    [
        ("https://example.com/blog/post", "seo-audit-example.com-"),
        ("http://Sub.Example.co.uk:8080/path", "seo-audit-sub.example.co.uk-8080-"),
        ("", "seo-audit-audit-"),
    ],
)
def test_safe_filename_slugifies_the_host(url: str, expected_prefix: str) -> None:
    name = safe_filename(url, "csv")
    assert name.startswith(expected_prefix)
    assert name.endswith(".csv")
    assert "://" not in name
    assert "/" not in name
