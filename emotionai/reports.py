import io
from xml.sax.saxutils import escape

import pandas as pd
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from . import config, stats


def _safe_cell(value):
    """Neutralise spreadsheet formula injection."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def to_csv(frame: pd.DataFrame) -> bytes:
    out = frame.drop(columns=["date"]).copy()
    out["confidence"] = (out["confidence"] * 100).round(1)
    out = out.rename(columns={"confidence": "confidence_percent", "time": "local_time"})
    for column in ("source", "detector", "expression"):
        out[column] = out[column].map(_safe_cell)
    return out.to_csv(index=False).encode("utf-8")


def _table(rows):
    table = Table(rows, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#101629")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
    ]))
    return table


def to_pdf(frame: pd.DataFrame, name: str, start, end, tz_name: str) -> bytes:
    buffer = io.BytesIO()
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(buffer, pagesize=A4, title="EmotionAI Report")
    info = stats.summary(frame)
    story = [
        Paragraph("EmotionAI Expression Report", styles["Title"]),
        Paragraph(f"Prepared for {escape(name)}", styles["Normal"]),
        Paragraph(f"Period: {start:%d %b %Y} to {end:%d %b %Y} ({escape(tz_name)})", styles["Normal"]),
        Spacer(1, 14),
    ]
    if frame.empty:
        story.append(Paragraph("No analyses were recorded in this period.", styles["Normal"]))
    else:
        counts = frame["expression"].value_counts()
        averages = frame.groupby("expression")["confidence"].mean()
        story += [
            Paragraph("Summary", styles["Heading2"]),
            _table([["Measure", "Value"], ["Sessions", info["sessions"]], ["Faces analyzed", info["faces"]],
                    ["Most frequent expression", info["top"].title()],
                    ["Average confidence", f"{info['confidence']:.1%}"]]),
            Spacer(1, 12), Paragraph("Faces by expression", styles["Heading2"]),
        ]
        chart_values = [int(counts.get(e, 0)) for e in config.EMOTIONS]
        drawing = Drawing(450, 180)
        chart = VerticalBarChart()
        chart.x, chart.y, chart.width, chart.height = 30, 25, 400, 140
        chart.data = [chart_values]
        chart.categoryAxis.categoryNames = [e.title() for e in config.EMOTIONS]
        chart.valueAxis.valueMin = 0
        chart.valueAxis.valueStep = max(1, -(-max(chart_values) // 5))
        chart.bars[0].fillColor = colors.HexColor("#0891B2")
        drawing.add(chart)
        story += [
            drawing,
            _table([["Expression", "Faces", "Average confidence"]] + [
                [e.title(), int(counts.get(e, 0)), f"{averages[e]:.1%}" if e in averages else "-"]
                for e in config.EMOTIONS]),
            Spacer(1, 12), Paragraph("Detail", styles["Heading2"]),
            _table([["Local time", "Source", "Face", "Expression", "Confidence"]] + [
                [f"{r.time:%d %b %Y %H:%M}", r.source, r.face_id, r.expression.title(), f"{r.confidence:.1%}"]
                for r in frame.itertuples()]),
        ]
    story += [Spacer(1, 16), Paragraph(
        "These results describe visible facial expressions as classified by a model. "
        "They do not show how a person actually feels and are not a medical assessment.", styles["Italic"])]
    doc.build(story)
    return buffer.getvalue()
