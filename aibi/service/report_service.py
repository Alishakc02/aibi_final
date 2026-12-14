import io

from openpyxl import Workbook
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate

from aibi.service import insight_service


def build(fmt: str) -> bytes:
    rows = insight_service.monthly()
    out = io.BytesIO()
    if fmt == "xlsx":
        wb = Workbook()
        wb.active.append(["Month", "Revenue"])
        for r in rows:
            wb.active.append([str(r["label"]), r["value"]])
        wb.save(out)
    elif fmt == "pdf":
        s = getSampleStyleSheet()
        lines = [f"{r['label']}: {r['value']}" for r in rows]
        lines.append(f"Total revenue: {sum(r['value'] for r in rows)}")
        SimpleDocTemplate(out).build([Paragraph("Sales Report", s["Title"])] + [Paragraph(x, s["Normal"]) for x in lines])
    else:
        raise ValueError("Format must be pdf or xlsx")
    return out.getvalue()
