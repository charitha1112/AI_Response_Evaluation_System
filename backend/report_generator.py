from io import BytesIO
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak
)


def generate_evaluation_pdf(batch_id, records):

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=45,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["Title"],
            alignment=TA_CENTER,
            fontSize=20,
            leading=25,
            spaceAfter=12
        )
    )

    styles.add(
        ParagraphStyle(
            name="SectionHeading",
            parent=styles["Heading2"],
            textColor=colors.HexColor("#174A7E"),
            spaceBefore=12,
            spaceAfter=8
        )
    )

    styles.add(
        ParagraphStyle(
            name="SmallText",
            parent=styles["BodyText"],
            fontSize=8,
            leading=11
        )
    )

    story = []

    successful = [
        r for r in records
        if r.get("status") == "Success"
    ]

    failed = [
        r for r in records
        if r.get("status") != "Success"
    ]

    scores = [
        float(r.get("final_score") or 0)
        for r in successful
        if r.get("final_score") is not None
    ]

    average_score = (
        sum(scores) / len(scores)
        if scores else 0
    )

    verdict_counts = {
        "Pass": 0,
        "Needs Improvement": 0,
        "Fail": 0
    }

    dimension_totals = {
        "relevance": [],
        "accuracy": [],
        "hallucination": [],
        "completeness": []
    }

    flagged_records = []

    for record in successful:

        verdict = record.get("verdict")

        if verdict in verdict_counts:
            verdict_counts[verdict] += 1

        for dimension in dimension_totals:

            value = record.get(f"{dimension}_score")

            if value is not None:
                dimension_totals[dimension].append(
                    float(value)
                )

        critical = record.get("critical_hallucination")
        contradiction = record.get("contradiction_detected")

        if critical or contradiction:
            flagged_records.append(record)

    dimension_averages = {}

    for dimension, values in dimension_totals.items():

        dimension_averages[dimension] = (
            sum(values) / len(values)
            if values else 0
        )

    # TITLE

    story.append(
        Paragraph(
            "AI Response Evaluation Report",
            styles["ReportTitle"]
        )
    )

    story.append(
        Paragraph(
            f"Batch ID: {batch_id}",
            styles["Normal"]
        )
    )

    story.append(
        Paragraph(
            f"Generated: {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}",
            styles["Normal"]
        )
    )

    story.append(Spacer(1, 18))

    # OVERALL SUMMARY

    story.append(
        Paragraph(
            "1. Overall Evaluation Summary",
            styles["SectionHeading"]
        )
    )

    summary_data = [
        ["Metric", "Result"],
        ["Total Records", str(len(records))],
        ["Successful Evaluations", str(len(successful))],
        ["Failed Evaluations", str(len(failed))],
        ["Average Score", f"{average_score:.2f}/10"],
        ["Pass", str(verdict_counts["Pass"])],
        ["Needs Improvement", str(verdict_counts["Needs Improvement"])],
        ["Fail", str(verdict_counts["Fail"])],
        ["Flagged Records", str(len(flagged_records))]
    ]

    summary_table = Table(
        summary_data,
        colWidths=[3.2 * inch, 2.5 * inch]
    )

    summary_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#174A7E")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 7),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE")
        ])
    )

    story.append(summary_table)

    # DIMENSION BREAKDOWN

    story.append(
        Paragraph(
            "2. Dimension-wise Score Breakdown",
            styles["SectionHeading"]
        )
    )

    dimension_data = [
        ["Evaluation Dimension", "Average Score"]
    ]

    for dimension, average in dimension_averages.items():

        dimension_data.append([
            dimension.capitalize(),
            f"{average:.2f}/10"
        ])

    dimension_table = Table(
        dimension_data,
        colWidths=[3.2 * inch, 2.5 * inch]
    )

    dimension_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#174A7E")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 7)
        ])
    )

    story.append(dimension_table)

    # INDIVIDUAL RECORDS

    story.append(
        Paragraph(
            "3. Individual Evaluation Results",
            styles["SectionHeading"]
        )
    )

    result_data = [
        ["Record", "Score", "Verdict", "Status"]
    ]

    for record in records:

        result_data.append([
            str(record.get("record_number", record.get("id", ""))),
            (
                f"{float(record.get('final_score')):.2f}"
                if record.get("final_score") is not None
                else "N/A"
            ),
            str(record.get("verdict") or "N/A"),
            str(record.get("status") or "Unknown")
        ])

    results_table = Table(
        result_data,
        repeatRows=1,
        colWidths=[
            0.9 * inch,
            0.9 * inch,
            1.8 * inch,
            1.5 * inch
        ]
    )

    results_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#174A7E")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 6),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE")
        ])
    )

    story.append(results_table)

    # FLAGGED RESPONSES

    story.append(
        Paragraph(
            "4. Flagged Responses and Reliability Issues",
            styles["SectionHeading"]
        )
    )

    if flagged_records:

        for index, record in enumerate(flagged_records, start=1):

            story.append(
                Paragraph(
                    f"<b>Flagged Record {index}</b>",
                    styles["Normal"]
                )
            )

            question = str(record.get("question") or "Not available")
            response = str(record.get("ai_response") or "Not available")

            story.append(
                Paragraph(
                    f"<b>Question:</b> {question}",
                    styles["SmallText"]
                )
            )

            story.append(
                Paragraph(
                    f"<b>AI Response:</b> {response}",
                    styles["SmallText"]
                )
            )

            story.append(Spacer(1, 8))

    else:

        story.append(
            Paragraph(
                "No critical hallucinations or contradictions "
                "were recorded in this batch.",
                styles["Normal"]
            )
        )

    # RECOMMENDATIONS

    story.append(
        Paragraph(
            "5. Improvement Recommendations",
            styles["SectionHeading"]
        )
    )

    recommendations = []

    if verdict_counts["Fail"] > 0:
        recommendations.append(
            "Review failed responses and investigate their "
            "accuracy and reliability."
        )

    if verdict_counts["Needs Improvement"] > 0:
        recommendations.append(
            "Improve completeness and relevance for responses "
            "that need improvement."
        )

    if flagged_records:
        recommendations.append(
            "Review flagged responses and verify their claims "
            "against reliable supporting evidence."
        )

    if failed:
        recommendations.append(
            "Investigate failed evaluations and correct the "
            "input records before rerunning the batch."
        )

    if not recommendations:
        recommendations.append(
            "Maintain the current evaluation quality and "
            "continue testing with diverse questions and responses."
        )

    for recommendation in recommendations:

        story.append(
            Paragraph(
                f"• {recommendation}",
                styles["Normal"]
            )
        )

        story.append(Spacer(1, 5))

    document.build(story)

    buffer.seek(0)

    return buffer