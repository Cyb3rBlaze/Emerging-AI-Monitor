from html import escape
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


REPORTS_DIR = Path(__file__).resolve().parents[2] / "generated_reports"


def ensure_reports_dir() -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    return REPORTS_DIR


def report_filename(report_id: str, generated_at: str) -> str:
    safe_stamp = (
        generated_at
        .replace(":", "")
        .replace("-", "")
        .replace("T", "-")
        .replace("+", "Z")
        .split(".")[0]
    )
    return f"daily-report-{safe_stamp}-{report_id[:8]}.pdf"


def report_file_path(report_id: str, generated_at: str) -> Path:
    return ensure_reports_dir() / report_filename(report_id, generated_at)


def report_file_url(filename: str) -> str:
    return f"/report-files/{filename}"


def report_text_filename(report_id: str, generated_at: str) -> str:
    safe_stamp = (
        generated_at
        .replace(":", "")
        .replace("-", "")
        .replace("T", "-")
        .replace("+", "Z")
        .split(".")[0]
    )
    return f"daily-report-social-{safe_stamp}-{report_id[:8]}.txt"


def report_text_path(report_id: str, generated_at: str) -> Path:
    return ensure_reports_dir() / report_text_filename(report_id, generated_at)


def _finding_score(finding: dict) -> int:
    return (
        int(finding.get("importance", 0)) * 3
        + int(finding.get("splash_factor", 0)) * 2
        + int(finding.get("legitimacy_score", 0)) * 2
    )


def _text(value: object) -> str:
    if value is None:
        return ""
    return escape(str(value))


def _attr(value: object) -> str:
    if value is None:
        return ""
    return escape(str(value), quote=True)


def _links_markup(links: list[dict], *, prefix: str | None = None, limit: int = 4) -> str:
    parts: list[str] = []
    for link in links[:limit]:
        label = _text(link.get("label", "Source link"))
        url = _attr(link.get("url", ""))
        if not url:
            continue
        link_type = _text(str(link.get("link_type", "")).upper())
        prefix_text = f"[{link_type}] " if link_type else ""
        parts.append(f'<link href="{url}" color="blue">{prefix_text}{label}</link>')

    if not parts:
        return ""

    joined = " | ".join(parts)
    if prefix:
        return f"{_text(prefix)} {joined}"
    return joined


def generate_report_pdf(
    output_path: Path,
    *,
    title: str,
    generated_at: str,
    query: str | None,
    documents_analyzed: int,
    findings_created: int,
    summary_paragraphs: list[str],
    key_links: list[dict],
    groups: list[dict],
    top_findings: list[dict],
):
    styles = getSampleStyleSheet()
    title_style = styles["Title"]
    section_style = styles["Heading2"]
    body_style = styles["BodyText"]
    body_style.leading = 14
    label_style = ParagraphStyle(
        "ReportLabel",
        parent=styles["BodyText"],
        textColor=colors.HexColor("#555555"),
        alignment=TA_LEFT,
    )
    link_style = ParagraphStyle(
        "ReportLink",
        parent=styles["BodyText"],
        textColor=colors.HexColor("#1d4ed8"),
        alignment=TA_LEFT,
        leading=13,
    )

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
    )

    story = [
        Paragraph(_text(title), title_style),
        Spacer(1, 0.15 * inch),
        Paragraph(f"Generated: {_text(generated_at)}", label_style),
        Paragraph(f"Documents analyzed: {documents_analyzed}", label_style),
        Paragraph(f"Findings created: {findings_created}", label_style),
    ]
    if query:
        story.append(Paragraph(f"Focus query: {_text(query)}", label_style))
    story.append(Spacer(1, 0.25 * inch))

    if summary_paragraphs:
        story.append(Paragraph("Summary", section_style))
        story.append(Spacer(1, 0.1 * inch))
        for paragraph in summary_paragraphs:
            story.append(Paragraph(_text(paragraph), body_style))
            story.append(Spacer(1, 0.1 * inch))
        story.append(Spacer(1, 0.08 * inch))

    if key_links:
        story.append(Paragraph("Key Links", section_style))
        story.append(Spacer(1, 0.1 * inch))
        for link in key_links:
            markup = _links_markup([link])
            if markup:
                story.append(Paragraph(markup, link_style))
                story.append(Spacer(1, 0.06 * inch))
        story.append(Spacer(1, 0.12 * inch))

    if top_findings:
        story.append(Paragraph("Top Findings", section_style))
        story.append(Spacer(1, 0.1 * inch))
        for index, finding in enumerate(top_findings, start=1):
            badges = (
                f"{_text(finding.get('source_group_name', ''))} | "
                f"Importance {finding.get('importance', 0)}/10 | "
                f"Splash {finding.get('splash_factor', 0)}/10 | "
                f"Legitimacy {finding.get('legitimacy_score', 0)}/10 | "
                f"Score {_finding_score(finding)}"
            )
            story.append(Paragraph(f"{index}. <b>{_text(finding.get('title', 'Untitled'))}</b>", body_style))
            story.append(Paragraph(badges, label_style))
            story.append(Paragraph(_text(finding.get("summary", "")), body_style))
            link_markup = _links_markup(
                finding.get("supporting_links", []),
                prefix="Relevant links:",
                limit=5,
            )
            if link_markup:
                story.append(Paragraph(link_markup, link_style))
            story.append(Spacer(1, 0.12 * inch))
        story.append(Spacer(1, 0.1 * inch))

    for group in groups:
        story.append(Paragraph(_text(group["source_group_name"]), section_style))
        summary_rows = [
            ["Documents analyzed", str(group.get("documents_analyzed", 0))],
            ["New documents", str(group.get("new_documents", 0))],
            ["Findings", str(group.get("findings_created", 0))],
        ]
        table = Table(summary_rows, colWidths=[1.7 * inch, 4.5 * inch])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d4d4d8")),
                    ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("LEADING", (0, 0), (-1, -1), 12),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(table)
        story.append(Spacer(1, 0.1 * inch))

        if not group.get("findings"):
            story.append(Paragraph("No new findings for this group.", label_style))
            story.append(Spacer(1, 0.18 * inch))
            continue

        for finding in group["findings"]:
            badges = (
                f"Importance {finding.get('importance', 0)}/10 | "
                f"Splash {finding.get('splash_factor', 0)}/10 | "
                f"Legitimacy {finding.get('legitimacy_score', 0)}/10 | "
                f"Score {_finding_score(finding)}"
            )
            story.append(Paragraph(f"<b>{_text(finding.get('title', 'Untitled'))}</b>", body_style))
            story.append(Paragraph(badges, label_style))
            story.append(Paragraph(_text(finding.get("summary", "")), body_style))
            link_markup = _links_markup(
                finding.get("supporting_links", []),
                prefix="Relevant links:",
                limit=5,
            )
            if link_markup:
                story.append(Paragraph(link_markup, link_style))
            story.append(Spacer(1, 0.12 * inch))
        story.append(Spacer(1, 0.18 * inch))

    doc.build(story)


def generate_report_text(output_path: Path, *, content: str):
    output_path.write_text(content.rstrip() + "\n", encoding="utf-8")
