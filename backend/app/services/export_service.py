import csv
import io
import json
from typing import Any

import openpyxl
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet


def export_csv_bytes(columns: list[str], rows: list[dict[str, Any]]) -> bytes:
    """Serialize tabular query results to UTF-8 CSV bytes."""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buf.getvalue().encode("utf-8")


def export_json_bytes(columns: list[str], rows: list[dict[str, Any]]) -> bytes:
    """Serialize query results to formatted JSON bytes."""
    payload = {"columns": columns, "row_count": len(rows), "rows": rows}
    return json.dumps(payload, indent=2, default=str).encode("utf-8")


def export_excel_bytes(columns: list[str], rows: list[dict[str, Any]], sheet_name: str = "QueryCraft") -> bytes:
    """Serialize query results to an XLSX workbook using openpyxl."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet_name[:31]
    ws.append(columns)
    for row in rows:
        ws.append([row.get(c) for c in columns])
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def export_pdf_bytes(
    title: str,
    columns: list[str],
    rows: list[dict[str, Any]],
    summary: str = "",
) -> bytes:
    """Generate a formatted enterprise PDF report using ReportLab."""
    out = io.BytesIO()
    doc = SimpleDocTemplate(out, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = [Paragraph(f"QueryCraft Report: {title}", styles["Title"]), Spacer(1, 12)]

    if summary:
        elements.append(Paragraph(summary, styles["Normal"]))
        elements.append(Spacer(1, 12))

    table_data = [columns] + [[str(row.get(c, "")) for c in columns] for row in rows[:50]]
    if columns:
        tbl = Table(table_data, repeatRows=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4f46e5")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                ]
            )
        )
        elements.append(tbl)
    doc.build(elements)
    return out.getvalue()
