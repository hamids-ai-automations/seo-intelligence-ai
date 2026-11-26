"""Report generation: JSON, CSV and PDF from a single audit result.

All three formats are produced from :func:`build_payload`, so the numbers in the
PDF can never disagree with the numbers in the JSON.
"""

from __future__ import annotations

import csv
import io
import json
from datetime import UTC, datetime
from pathlib import Path
from xml.sax.saxutils import escape

from modules.config import APP_NAME, APP_VERSION, REPORT_DIR
from modules.models import AuditResult

_CSV_COLUMNS: tuple[str, ...] = (
    "rule_id",
    "category",
    "severity",
    "status",
    "title",
    "detail",
    "recommendation",
    "points",
    "evidence",
    "reference",
)


def build_payload(audit: AuditResult) -> dict[str, object]:
    """Canonical, versioned report payload shared by every exporter."""
    return {
        "app": {"name": APP_NAME, "version": APP_VERSION},
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "url": audit.url,
        "final_url": audit.facts.final_url,
        "target_keyword": audit.target_keyword,
        "score": audit.score,
        "grade": audit.grade,
        "source": audit.source,
        "categories": [
            {
                "category": row.category,
                "label": row.label,
                "weight": row.weight,
                "earned": row.earned,
                "findings_total": row.findings_total,
                "findings_failed": row.findings_failed,
            }
            for row in audit.categories
        ],
        "summary": _counts(audit),
        "findings": [
            {
                "rule_id": finding.rule_id,
                "category": finding.category,
                "severity": finding.severity,
                "status": finding.status,
                "title": finding.title,
                "detail": finding.detail,
                "recommendation": finding.recommendation,
                "points": finding.points,
                "evidence": finding.evidence,
                "reference": finding.reference,
            }
            for finding in audit.findings
        ],
        "page_facts": {
            "status_code": audit.facts.status_code,
            "title": audit.facts.title,
            "meta_description": audit.facts.meta_description,
            "canonical": audit.facts.canonical,
            "word_count": audit.facts.word_count,
            "html_bytes": audit.facts.html_bytes,
            "h1_count": sum(1 for level, _ in audit.facts.headings if level == 1),
            "images": [{"src": src, "alt": alt} for src, alt in audit.facts.images],
            "jsonld_blocks": audit.facts.jsonld_blocks,
        },
        "pagespeed": None
        if audit.pagespeed is None
        else {
            "score": audit.pagespeed.performance_score,
            "strategy": audit.pagespeed.strategy,
            "source": audit.pagespeed.source,
            "metrics": dict(audit.pagespeed.metrics),
            "note": audit.pagespeed.note,
        },
    }


def _counts(audit: AuditResult) -> dict[str, int]:
    counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0, "passed": 0}
    for finding in audit.findings:
        if finding.status == "pass":
            counts["passed"] += 1
        else:
            counts[finding.severity] = counts.get(finding.severity, 0) + 1
    return counts


def to_json_bytes(audit: AuditResult) -> bytes:
    return json.dumps(build_payload(audit), indent=2, ensure_ascii=False).encode("utf-8")


def to_csv_bytes(audit: AuditResult) -> bytes:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(_CSV_COLUMNS), extrasaction="ignore")
    writer.writeheader()
    for finding in audit.findings:
        writer.writerow(
            {
                "rule_id": finding.rule_id,
                "category": finding.category,
                "severity": finding.severity,
                "status": finding.status,
                "title": finding.title,
                "detail": finding.detail,
                "recommendation": finding.recommendation,
                "points": finding.points,
                "evidence": finding.evidence,
                "reference": finding.reference,
            }
        )
    # utf-8-sig keeps Excel from mangling accented characters.
    return buffer.getvalue().encode("utf-8-sig")


def _safe(text: object) -> str:
    """PDF fonts are Latin-1: transliterate anything outside it instead of crashing."""
    return str(text or "").encode("latin-1", "replace").decode("latin-1")


def _para(text: object) -> str:
    """Escape reportlab's Paragraph mini-XML so audit text renders literally.

    Recommendations legitimately quote markup such as ``<link rel="canonical">``.
    Unescaped, reportlab parses those angle brackets as tags and aborts the build,
    so escaping happens here rather than in table cells, which are drawn verbatim.
    """
    return escape(_safe(text), {'"': "&quot;", "'": "&apos;"})


def to_pdf_bytes(audit: AuditResult) -> bytes:
    """Build the PDF with reportlab platypus; returns bytes for st.download_button."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=16 * mm,
        title=_safe(f"{APP_NAME} audit report"),
        author="Muhammad Hamid",
    )

    styles = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=styles["BodyText"], fontSize=9, leading=12, alignment=TA_LEFT)
    small = ParagraphStyle(
        "small", parent=body, fontSize=7.5, leading=9.5, textColor=colors.HexColor("#475569")
    )
    heading = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=12, spaceBefore=10, spaceAfter=4)

    story: list[object] = []
    story.append(Paragraph(_para(APP_NAME), styles["Title"]))
    story.append(Paragraph(_para("Website SEO audit report"), body))
    story.append(Spacer(1, 6))

    meta_rows = [
        ["URL", _safe(audit.facts.final_url or audit.url)],
        ["Target keyword", _safe(audit.target_keyword or "not set")],
        ["Score", f"{audit.score} / 100 (grade {audit.grade})"],
        ["Data source", _safe(audit.source)],
        ["Generated", datetime.now().strftime("%Y-%m-%d %H:%M")],
    ]
    meta_table = Table(meta_rows, colWidths=[40 * mm, 120 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#334155")),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(meta_table)

    story.append(Paragraph("Category scores", heading))
    cat_rows = [["Category", "Earned", "Weight", "Findings", "Failed"]]
    for row in audit.categories:
        cat_rows.append(
            [
                _safe(row.label),
                f"{row.earned}",
                f"{row.weight}",
                f"{row.findings_total}",
                f"{row.findings_failed}",
            ]
        )
    cat_table = Table(cat_rows, colWidths=[60 * mm, 25 * mm, 25 * mm, 25 * mm, 25 * mm])
    cat_table.setStyle(_table_style())
    story.append(cat_table)

    counts = _counts(audit)
    story.append(Paragraph("Severity summary", heading))
    sev_rows = [["Critical", "High", "Medium", "Low", "Passed"]]
    sev_rows.append(
        [
            str(counts["critical"]),
            str(counts["high"]),
            str(counts["medium"]),
            str(counts["low"]),
            str(counts["passed"]),
        ]
    )
    sev_table = Table(sev_rows, colWidths=[30 * mm] * 5)
    sev_table.setStyle(_table_style())
    story.append(sev_table)

    story.append(Paragraph("Findings", heading))
    actionable = [f for f in audit.findings if f.status != "pass"]
    if not actionable:
        story.append(Paragraph("No failing checks were recorded on this page.", body))
    for finding in actionable:
        story.append(
            Paragraph(
                "<b>"
                f"[{_para(finding.severity.upper())}] {_para(finding.title)}"
                "</b> - "
                f"{_para(finding.category)} (-{finding.points} pts)",
                body,
            )
        )
        story.append(Paragraph(_para(f"Detail: {finding.detail}"), small))
        story.append(Paragraph(_para(f"Fix: {finding.recommendation}"), small))
        if finding.evidence:
            story.append(Paragraph(_para(f"Evidence: {finding.evidence}"), small))
        story.append(Spacer(1, 4))

    if audit.pagespeed is not None:
        story.append(Paragraph("PageSpeed", heading))
        story.append(
            Paragraph(
                _safe(
                    f"Performance score {audit.pagespeed.performance_score} "
                    f"(strategy {audit.pagespeed.strategy}, source {audit.pagespeed.source})."
                ),
                body,
            )
        )
        for metric, value in audit.pagespeed.metrics.items():
            story.append(Paragraph(_para(f"{metric}: {value}"), small))

    story.append(Spacer(1, 8))
    story.append(
        Paragraph(
            _safe(
                f"Generated by {APP_NAME} v{APP_VERSION}. Scores are derived from the rules in modules/auditor.py; "
                "performance and backlink figures are labelled by data source."
            ),
            small,
        )
    )

    doc.build(story)
    return buffer.getvalue()


def _table_style():
    from reportlab.lib import colors
    from reportlab.platypus import TableStyle

    return TableStyle(
        [
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
        ]
    )


def safe_filename(url: str, suffix: str) -> str:
    host = url.split("://", 1)[-1].split("/", 1)[0] or "audit"
    slug = "".join(ch if ch.isalnum() or ch in "-." else "-" for ch in host).strip("-").lower()
    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    return f"seo-audit-{slug}-{stamp}.{suffix}"


def write_report_files(audit: AuditResult, directory: Path | None = None) -> dict[str, Path]:
    """Persist all three formats under reports/ and return their paths."""
    target_dir = Path(directory or REPORT_DIR)
    target_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "json": target_dir / safe_filename(audit.url, "json"),
        "csv": target_dir / safe_filename(audit.url, "csv"),
        "pdf": target_dir / safe_filename(audit.url, "pdf"),
    }
    paths["json"].write_bytes(to_json_bytes(audit))
    paths["csv"].write_bytes(to_csv_bytes(audit))
    paths["pdf"].write_bytes(to_pdf_bytes(audit))
    return paths
