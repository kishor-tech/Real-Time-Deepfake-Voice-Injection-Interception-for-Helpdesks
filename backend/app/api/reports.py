from datetime import date, datetime, time, timezone
from io import BytesIO
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.api.auth import get_current_user, require_role
from app.services.call_service import fetch_authorized_call_logs

router = APIRouter(prefix="/api/reports", tags=["Reports"])


class ReportRequest(BaseModel):
    period: str = "last30"
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    call_status: str = "ALL"
    classification: str = "ALL"
    risk_level: str = "ALL"


def _pdf_response(buffer: BytesIO, filename: str) -> Response:
    buffer.seek(0)
    return Response(
        content=buffer.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/call-logs/pdf")
async def generate_call_report(
    request: ReportRequest,
    agent: dict = Depends(require_role("agent")),
):
    try:
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    except ImportError as exc:
        raise HTTPException(status_code=503, detail="PDF reporting dependency is not installed.") from exc

    if request.period == "custom":
        if not request.start_date or not request.end_date:
            raise HTTPException(status_code=422, detail="Custom reports require a start and end date.")
        if request.start_date > request.end_date:
            raise HTTPException(status_code=422, detail="Start date must not be after end date.")
        start = datetime.combine(request.start_date, time.min, tzinfo=timezone.utc)
        end = datetime.combine(request.end_date, time.max, tzinfo=timezone.utc)
    else:
        days = {"today": 1, "last7": 7, "last30": 30, "last90": 90}.get(request.period, 30)
        end = datetime.now(timezone.utc)
        start = datetime(end.year, end.month, end.day, tzinfo=timezone.utc)
        if days > 1:
            from datetime import timedelta
            start = end - timedelta(days=days)

    records = await fetch_authorized_call_logs(agent)
    filtered = []
    for record in records:
        timestamp = record.get("timestamp") or record.get("created_at") or record.get("start_time")
        try:
            record_date = datetime.fromisoformat(str(timestamp).replace("Z", "+00:00"))
            if record_date.tzinfo is None:
                record_date = record_date.replace(tzinfo=timezone.utc)
            if record_date < start or record_date > end:
                continue
        except (TypeError, ValueError):
            continue

        if request.call_status != "ALL" and str(record.get("status", "")).lower() != request.call_status.lower():
            continue
        classification = str(record.get("detection_status") or record.get("status") or "")
        if request.classification != "ALL" and classification.upper() != request.classification.upper():
            continue
        try:
            score = float(record.get("risk_score") or 0)
        except (TypeError, ValueError):
            score = 0
        risk_bucket = "high" if score >= 70 else "medium" if score >= 40 else "low"
        if request.risk_level != "ALL" and risk_bucket != request.risk_level.lower():
            continue
        filtered.append(record)

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=14 * mm,
        leftMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title="VoiceGuard AI - Call Security Analysis Report",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="CenterTitle", parent=styles["Title"], alignment=TA_CENTER, textColor=colors.HexColor("#172554")))
    story = [
        Paragraph("VoiceGuard AI - Call Security Analysis Report", styles["CenterTitle"]),
        Spacer(1, 5 * mm),
        Paragraph(f"Authenticated agent: {agent.get('name', 'Unknown')}", styles["Normal"]),
        Paragraph(f"Report ID: VG-PDF-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}", styles["Normal"]),
        Paragraph(f"Reporting period: {start.date().isoformat()} to {end.date().isoformat()}", styles["Normal"]),
        Paragraph(f"Generated: {datetime.now(timezone.utc).isoformat()}", styles["Normal"]),
        Spacer(1, 5 * mm),
        Paragraph("Executive Summary", styles["Heading2"]),
    ]

    total = len(filtered)
    completed = sum(str(record.get("status", "")).lower() == "completed" for record in filtered)
    deepfake = sum(str(record.get("detection_status", "")).upper() == "DEEPFAKE_BLOCKED" for record in filtered)
    verified = sum(str(record.get("detection_status", "")).upper() == "VERIFIED_HUMAN" for record in filtered)
    durations = [float(record.get("duration") or 0) for record in filtered]
    scores = [float(record.get("risk_score") or 0) for record in filtered if record.get("risk_score") is not None]
    average_duration = sum(durations) / len(durations) if durations else 0
    average_score = sum(scores) / len(scores) if scores else 0

    summary = [
        ["Metric", "Value"],
        ["Total authorized calls", str(total)],
        ["Completed calls", str(completed)],
        ["Deepfake detections", str(deepfake)],
        ["Verified human calls", str(verified)],
        ["Average duration (seconds)", f"{average_duration:.1f}"],
        ["Average risk score", f"{average_score:.1f}%"],
    ]
    summary_table = Table(summary, repeatRows=1)
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.extend([summary_table, Spacer(1, 5 * mm), Paragraph("Detailed Call History", styles["Heading2"])])

    if not filtered:
        story.append(Paragraph("No authorized calls matched the selected report filters.", styles["Normal"]))
    else:
        table_data = [["Call ID", "Customer", "Timestamp", "Duration", "Status", "Risk", "Classification"]]
        for record in filtered:
            table_data.append([
                str(record.get("call_id") or record.get("id") or ""),
                str(record.get("customer_name") or record.get("customer_id") or ""),
                str(record.get("timestamp") or record.get("created_at") or ""),
                str(record.get("duration") or ""),
                str(record.get("status") or ""),
                f"{float(record.get('risk_score') or 0):.1f}%",
                str(record.get("detection_status") or ""),
            ])
        detail_table = Table(table_data, repeatRows=1, colWidths=[24 * mm, 26 * mm, 33 * mm, 18 * mm, 21 * mm, 16 * mm, 30 * mm])
        detail_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(detail_table)

    story.extend([
        PageBreak(),
        Paragraph("AI Security Analysis", styles["Heading2"]),
        Paragraph(
            f"This report contains {deepfake} deepfake classification(s), "
            f"{verified} verified human classification(s), and {total} authorized call record(s). "
            "Risk scores are model estimates and must not be treated as definitive proof.",
            styles["Normal"],
        ),
        Spacer(1, 5 * mm),
        Paragraph("Anomaly Summary", styles["Heading2"]),
    ])
    anomaly_rows = [["Call ID", "Anomalies"]]
    for record in filtered:
        anomalies = record.get("anomalies") or []
        anomaly_rows.append([
            str(record.get("call_id") or record.get("id") or ""),
            "; ".join(str(item) for item in anomalies) if anomalies else "None recorded",
        ])
    if len(anomaly_rows) == 1:
        anomaly_rows.append(["-", "None recorded"])
    anomaly_table = Table(anomaly_rows, repeatRows=1, colWidths=[35 * mm, 130 * mm])
    anomaly_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
    ]))
    story.extend([anomaly_table, Spacer(1, 5 * mm), Paragraph("Conclusion", styles["Heading2"]),
                  Paragraph("The report was generated from the authenticated agent's authorized MongoDB call records.", styles["Normal"])])

    def add_footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.drawString(14 * mm, 8 * mm, "VoiceGuard AI - Confidential")
        canvas.drawRightString(A4[0] - 14 * mm, 8 * mm, f"Page {doc.page}")
        canvas.restoreState()

    document.build(story, onFirstPage=add_footer, onLaterPages=add_footer)
    buffer.seek(0)
    filename = f"voiceguard_ai_security_report_{date.today().isoformat()}.pdf"
    return Response(
        content=buffer.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
