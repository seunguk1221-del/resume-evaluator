"""PDF report generation using ReportLab."""
from __future__ import annotations

import io
from datetime import datetime
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


REC_COLORS = {
    "Pass": "#1f8a3a",
    "Hold": "#c97a00",
    "Reject": "#b00020",
}


def _styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "title", parent=base["Title"], fontSize=20, spaceAfter=12, alignment=0
        ),
        "h2": ParagraphStyle(
            "h2", parent=base["Heading2"], fontSize=13, spaceBefore=12, spaceAfter=6
        ),
        "body": ParagraphStyle("body", parent=base["BodyText"], fontSize=10, leading=14),
        "small": ParagraphStyle("small", parent=base["BodyText"], fontSize=9, leading=12),
        "rec": ParagraphStyle("rec", parent=base["BodyText"], fontSize=12, spaceAfter=6),
    }


def generate_pdf_report(
    applicant_name: str,
    evaluation: dict[str, Any],
    notes: str = "",
) -> bytes:
    """Render an evaluation as a PDF and return the bytes."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
        title=f"Resume Evaluation - {applicant_name}",
    )
    styles = _styles()
    story: list[Any] = []

    story.append(Paragraph(f"Resume Evaluation: {applicant_name}", styles["title"]))
    story.append(
        Paragraph(
            f"Specialization: {evaluation.get('specialization') or 'N/A'} "
            f"&nbsp;&nbsp;|&nbsp;&nbsp; Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            styles["small"],
        )
    )
    story.append(Spacer(1, 0.4 * cm))

    rec = evaluation.get("recommendation", "Hold")
    rec_color = REC_COLORS.get(rec, "#000000")
    story.append(
        Paragraph(
            f"<b>Overall Score:</b> {evaluation.get('overall_score', 'N/A')} / 100 "
            f"&nbsp;&nbsp;|&nbsp;&nbsp; <b>Recommendation:</b> "
            f'<font color="{rec_color}"><b>{rec}</b></font>',
            styles["rec"],
        )
    )
    if summary := evaluation.get("overall_summary"):
        story.append(Paragraph(summary, styles["body"]))

    story.append(Paragraph("Category Scores", styles["h2"]))
    scores = evaluation.get("scores", {})
    score_rows = [["Category", "Score", "Rationale"]]
    pretty = {
        "diligence": "Diligence",
        "job_fit": "Job Fit",
        "growth_potential": "Growth Potential",
        "communication": "Communication",
    }
    for key, label in pretty.items():
        s = scores.get(key, {})
        score_rows.append(
            [
                label,
                str(s.get("score", "-")),
                Paragraph(s.get("rationale", ""), styles["small"]),
            ]
        )
    tbl = Table(score_rows, colWidths=[4 * cm, 1.6 * cm, 11 * cm])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#222")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("ALIGN", (1, 1), (1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cccccc")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f6f6f6")]),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(tbl)

    story.append(Paragraph("Top 3 Strengths", styles["h2"]))
    for s in evaluation.get("strengths", []):
        story.append(Paragraph(f"&#8226; {s}", styles["body"]))

    story.append(Paragraph("Top 3 Concerns", styles["h2"]))
    for c in evaluation.get("concerns", []):
        story.append(Paragraph(f"&#8226; {c}", styles["body"]))

    story.append(Paragraph("Recommended Interview Questions", styles["h2"]))
    for i, q in enumerate(evaluation.get("interview_questions", []), 1):
        story.append(Paragraph(f"{i}. {q}", styles["body"]))

    if tools := evaluation.get("tools_detected"):
        story.append(Paragraph("Detected Tools", styles["h2"]))
        story.append(Paragraph(", ".join(tools), styles["body"]))

    gaps = evaluation.get("gaps", [])
    if gaps:
        story.append(Paragraph("Timeline Gaps (6+ months)", styles["h2"]))
        gap_rows = [["From", "To", "Months", "Note"]]
        for g in gaps:
            gap_rows.append(
                [
                    g.get("start_date", "-"),
                    g.get("end_date", "-"),
                    str(g.get("duration_months", "-")),
                    Paragraph(g.get("note", ""), styles["small"]),
                ]
            )
        gtbl = Table(gap_rows, colWidths=[2.5 * cm, 2.5 * cm, 2 * cm, 9.6 * cm])
        gtbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#b00020")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cccccc")),
                ]
            )
        )
        story.append(gtbl)

    if notes and notes.strip():
        story.append(Paragraph("Evaluator Notes", styles["h2"]))
        story.append(Paragraph(notes.replace("\n", "<br/>"), styles["body"]))

    doc.build(story)
    buf.seek(0)
    return buf.getvalue()
