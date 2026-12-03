from datetime import datetime
from io import BytesIO
from typing import Dict, Tuple

import pandas as pd
from fpdf import FPDF

from config import EXPORT_COLUMNS
from src.analytics import summary_metrics


def _neutralise(value):
    if isinstance(value, str) and value[:1] in {"=", "+", "-", "@"}:
        return "'" + value
    return value


def _pdf_text(value) -> str:
    text = str(value)
    try:
        text.encode("latin-1")
        return text
    except UnicodeEncodeError:
        return text.encode("latin-1", "replace").decode("latin-1")


def generate_csv(df: pd.DataFrame) -> Tuple[bytes, str]:
    export = df.reindex(columns=EXPORT_COLUMNS).copy()
    for column in export.select_dtypes(include=["object", "string"]).columns:
        export[column] = export[column].apply(_neutralise)
    filename = f"student_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return export.to_csv(index=False).encode("utf-8-sig"), filename


def generate_excel(df: pd.DataFrame) -> Tuple[bytes, str]:
    export = df.reindex(columns=EXPORT_COLUMNS).copy()
    for column in export.select_dtypes(include=["object", "string"]).columns:
        export[column] = export[column].apply(_neutralise)
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        export.to_excel(writer, index=False, sheet_name="Students")
    filename = f"student_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    return buffer.getvalue(), filename


def generate_pdf(
    df: pd.DataFrame, quality_report: Dict | None = None
) -> Tuple[bytes, str]:
    metrics = summary_metrics(df)
    pdf = FPDF()
    pdf.add_page()

    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, _pdf_text("Student Performance Data Report"), 0, 1, "C")

    pdf.set_font("Arial", "", 10)
    pdf.cell(0, 7, _pdf_text(datetime.now().strftime("%B %d, %Y at %I:%M %p")), 0, 1)
    pdf.cell(0, 7, _pdf_text(f"Total students: {metrics['total_students']}"), 0, 1)
    if quality_report:
        pdf.cell(
            0,
            7,
            _pdf_text(f"Data quality score: {quality_report.get('quality_score', 0)}%"),
            0,
            1,
        )
    pdf.ln(4)

    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 8, _pdf_text("Summary Metrics"), 0, 1)
    pdf.set_font("Arial", "", 10)
    summary_lines = [
        f"Average total marks: {metrics['avg_total_marks']}",
        f"Average attendance: {metrics['avg_attendance']}%",
        f"Average assignment completion: {metrics['avg_assignment']}%",
        f"High / Medium / Low: {metrics['high_count']} / {metrics['medium_count']} / {metrics['low_count']}",
        f"Students needing attention: {metrics['attention_count']} ({metrics['attention_pct']}%)",
    ]
    for line in summary_lines:
        pdf.cell(0, 6, _pdf_text(line), 0, 1)
    pdf.ln(4)

    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 8, _pdf_text("Top 10 Students by Total Marks"), 0, 1)
    pdf.set_font("Arial", "", 9)
    if df.empty:
        pdf.cell(0, 6, _pdf_text("No records available"), 0, 1)
    else:
        top = df.sort_values("total_marks", ascending=False).head(10)
        for _, row in top.iterrows():
            line = (
                f"{row['student_id']} | {str(row['name'])[:20]} | "
                f"{row['total_marks']:.1f} | {row['performance_band']}"
            )
            pdf.cell(0, 6, _pdf_text(line), 0, 1)

    filename = f"student_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    output = pdf.output(dest="S")
    pdf_bytes = output.encode("latin-1") if isinstance(output, str) else bytes(output)
    return pdf_bytes, filename
