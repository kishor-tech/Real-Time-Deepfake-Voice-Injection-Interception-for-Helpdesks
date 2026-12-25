from fastapi import APIRouter, Query, HTTPException, Depends
from typing import List

from app.models.call_log import CallLogResponse, MetricsResponse
from app.services import call_service
from app.api.auth import get_current_user
from fastapi.responses import StreamingResponse
import csv
import io
from datetime import date
from datetime import datetime
from io import BytesIO
from fastapi.responses import StreamingResponse, Response

router = APIRouter(prefix="/api/call-logs", tags=["Call Logs"])


@router.get("", response_model=List[CallLogResponse])
async def get_logs(
    search: str = Query("", description="Search by Caller ID or Call ID"),
    status: str = Query("ALL", description="Filter by status"),
    current_user: dict = Depends(get_current_user),
):
    return await call_service.fetch_call_logs(
        search=search,
        status=status,
        current_user=current_user,
    )


@router.get("/page")
async def get_logs_page(
    search: str = Query(""),
    status: str = Query("ALL"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
):
    return await call_service.fetch_authorized_call_logs_page(
        current_user=current_user,
        search=search,
        status=status,
        page=page,
        page_size=page_size,
    )


@router.get("/metrics", response_model=MetricsResponse)
async def get_metrics(current_user: dict = Depends(get_current_user)):
    return await call_service.fetch_metrics(current_user)


@router.get("/{call_id}", response_model=CallLogResponse)
async def get_single_call(call_id: str, current_user: dict = Depends(get_current_user)):
    call = await call_service.fetch_call_by_id(call_id, current_user)

    if not call:
        raise HTTPException(
            status_code=404,
            detail="Call record not found",
        )

    return call


def csv_safe(value) -> str:
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        text = "'" + text
    return text


@router.get("/export/csv")
async def export_csv(
    search: str = Query("", description="Filtered search"),
    status: str = Query("ALL", description="Filtered status"),
    current_user: dict = Depends(get_current_user),
):
    records = await call_service.fetch_authorized_call_logs(current_user, search, status)
    if not records:
        raise HTTPException(status_code=404, detail="No authorized call records are available for export.")

    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow([
        "Call ID", "Customer ID", "Agent ID", "Caller", "Agent",
        "Call Start Time", "Call End Time", "Duration", "Call Status",
        "AI Risk Score", "Deepfake Classification", "Attack Type", "Anomalies",
    ])
    for record in records:
        anomalies = record.get("anomalies") or []
        writer.writerow([
            csv_safe(record.get("call_id") or record.get("id")),
            csv_safe(record.get("customer_id") or record.get("caller_id")),
            csv_safe(record.get("agent_id")),
            csv_safe(record.get("customer_name") or record.get("caller_id")),
            csv_safe(record.get("agent_name") or record.get("agent")),
            csv_safe(record.get("start_time") or record.get("timestamp") or record.get("created_at")),
            csv_safe(record.get("end_time")),
            csv_safe(record.get("duration", "")),
            csv_safe(record.get("status")),
            csv_safe(record.get("risk_score", "")),
            csv_safe(record.get("detection_status") or record.get("status")),
            csv_safe(record.get("attack_type")),
            csv_safe("; ".join(anomalies)),
        ])

    output.seek(0)
    filename = (
        f"voiceguard_customer_call_logs_{date.today().isoformat()}.csv"
        if current_user["role"] == "customer"
        else f"voiceguard_agent_call_logs_{date.today().isoformat()}.csv"
    )
    return StreamingResponse(
        iter([output.getvalue().encode("utf-8-sig")]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _build_simple_pdf(title: str, subtitle: str, records: list[dict], filename: str) -> Response:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.graphics.shapes import Drawing, String
    from reportlab.graphics.charts.barcharts import VerticalBarChart
    from reportlab.lib.enums import TA_LEFT, TA_RIGHT

    buffer = BytesIO()
    styles = getSampleStyleSheet()
    navy = colors.HexColor("#0F1B33")
    blue = colors.HexColor("#2563EB")
    cyan = colors.HexColor("#22D3EE")
    white = colors.white
    styles.add(ParagraphStyle(name="VGSection", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=13, leading=16, textColor=navy, spaceBefore=7, spaceAfter=6))
    styles.add(ParagraphStyle(name="VGCell", parent=styles["Normal"], fontName="Helvetica", fontSize=7.2, leading=9, textColor=colors.HexColor("#1E293B")))
    styles.add(ParagraphStyle(name="VGCellHeader", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=7, leading=8, textColor=white))
    styles.add(ParagraphStyle(name="VGSmall", parent=styles["Normal"], fontName="Helvetica", fontSize=8, leading=10, textColor=colors.HexColor("#475569")))

    report_id = datetime.now().strftime("VG-%Y%m%d-%H%M%S")
    generated = datetime.now().strftime("%d %b %Y, %I:%M %p")

    def format_timestamp(value):
        if not value:
            return "Unavailable"
        try:
            text = str(value).strip()
            parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
            if parsed.tzinfo is not None:
                local = parsed.astimezone()
            else:
                local = parsed
            return local.strftime("%d %b %Y, %I:%M %p")
        except (TypeError, ValueError):
            return str(value)

    def compact_classification(value):
        text = str(value or "NOT_ANALYZED").upper()
        if text == "VERIFIED_HUMAN":
            return "VERIFIED HUMAN"
        if text == "DEEPFAKE_BLOCKED":
            return "DEEPFAKE SUSPECTED"
        if text in ("PENDING", "NOT_ANALYZED", "INCONCLUSIVE"):
            return text.replace("_", " ")
        return text.replace("_", " ")

    def format_risk(value):
        try:
            return f"{float(value):.1f}%"
        except (TypeError, ValueError):
            return "Unavailable"

    page_size = landscape(A4) if len(records) > 1 else A4
    document = BaseDocTemplate(
        buffer,
        pagesize=page_size,
        title=title,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=22 * mm,
        bottomMargin=16 * mm,
        author="VoiceGuard AI",
    )

    def on_page(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(navy)
        canvas.rect(0, page_size[1] - 16 * mm, page_size[0], 16 * mm, fill=1, stroke=0)
        canvas.setFillColor(white)
        canvas.setFont("Helvetica-Bold", 9)
        canvas.drawString(14 * mm, page_size[1] - 10 * mm, "VOICEGUARD AI")
        canvas.setFont("Helvetica", 8)
        canvas.drawRightString(page_size[0] - 14 * mm, page_size[1] - 10 * mm, "SECURITY INTELLIGENCE")
        canvas.setFillColor(colors.HexColor("#CBD5E1"))
        canvas.setFont("Helvetica", 8)
        canvas.drawString(14 * mm, 8 * mm, "VoiceGuard AI - Confidential")
        canvas.drawRightString(page_size[0] - 14 * mm, 8 * mm, f"Page {doc.page}")
        canvas.restoreState()

    frame = Frame(document.leftMargin, document.bottomMargin, document.width, document.height, id="main")
    document.addPageTemplates([PageTemplate(id="voiceguard", frames=[frame], onPage=on_page)])

    scores = []
    for record in records:
        try:
            if record.get("risk_score") is not None:
                scores.append(float(record.get("risk_score")))
        except (TypeError, ValueError):
            pass
    average_risk = sum(scores) / len(scores) if scores else None
    durations = []
    for record in records:
        try:
            if record.get("duration") is not None:
                durations.append(float(record.get("duration")))
        except (TypeError, ValueError):
            pass
    average_duration = sum(durations) / len(durations) if durations else 0
    completed = sum(str(record.get("status", "")).lower() == "completed" for record in records)
    deepfake = sum(str(record.get("detection_status", "")).upper() == "DEEPFAKE_BLOCKED" for record in records)
    verified = sum(str(record.get("detection_status", "")).upper() == "VERIFIED_HUMAN" for record in records)
    primary_status = str(records[0].get("status", "Unknown")) if len(records) == 1 else f"{len(records)} authorized records"
    primary_classification = compact_classification(records[0].get("detection_status")) if len(records) == 1 else ("MIXED" if deepfake and verified else ("DEEPFAKE SUSPECTED" if deepfake else ("VERIFIED HUMAN" if verified else "NOT ANALYZED")))
    primary_duration = records[0].get("duration") if len(records) == 1 else average_duration

    available_width = page_size[0] / mm - 28
    card_width = available_width / 4

    def kpi_card(value, label, accent):
        value_text = str(value)
        font_size = 11 if len(value_text) > 18 else 13 if len(value_text) > 12 else 16
        return Table([[
            Paragraph(f"<font size='{font_size}'><b>{value_text}</b></font><br/><font size='7'>{label}</font>", ParagraphStyle(
                name=f"kpi{label}", parent=styles["Normal"], alignment=TA_LEFT, textColor=navy, leading=11
            ))
        ]], colWidths=[card_width * mm], rowHeights=[22 * mm], style=TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
            ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#CBD5E1")),
            ("LINEABOVE", (0, 0), (-1, 0), 3, accent),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))

    kpi_table = Table([[
        kpi_card("Not available" if primary_duration is None else f"{float(primary_duration):.0f}s", "CALL DURATION", blue),
        kpi_card(f"{average_risk:.1f}%" if average_risk is not None else "Unavailable", "RISK SCORE", cyan),
        kpi_card(primary_classification, "VOICE CLASSIFICATION", colors.HexColor("#7C3AED")),
        kpi_card(primary_status, "CALL STATUS", colors.HexColor("#059669")),
    ]], colWidths=[((page_size[0] / mm - 28) / 4) * mm] * 4)
    kpi_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
    ]))

    story = [
        Table([[
            Paragraph("<b>VOICEGUARD AI</b><br/><font size='7'>VOICE SECURITY INTELLIGENCE</font>",
                      ParagraphStyle(name="headerbrand", parent=styles["Normal"], textColor=white, fontSize=11, leading=13)),
            Paragraph(title, ParagraphStyle(name="headertitle", parent=styles["Normal"], textColor=white, fontSize=13, leading=15, alignment=TA_RIGHT)),
        ]], colWidths=[55 * mm, (available_width - 55) * mm], style=TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), navy),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ])),
        Spacer(1, 5 * mm),
        Paragraph(subtitle, styles["VGSmall"]),
        Paragraph(f"<b>Report ID:</b> {report_id} &nbsp;&nbsp; <b>Generated:</b> {datetime.now().strftime('%d %b %Y, %I:%M %p')}", styles["VGSmall"]),
        Spacer(1, 4 * mm),
        kpi_table,
        Spacer(1, 6 * mm),
        Paragraph("Executive Summary", styles["VGSection"]),
        Paragraph(
            f"This report contains {len(records)} authorized call record(s), {completed} completed call(s), "
            f"{deepfake} deepfake-suspected result(s), and {verified} verified-human result(s). "
            "Risk scores are model estimates and are not definitive identity or authenticity proof.",
            styles["Normal"],
        ),
        Spacer(1, 4 * mm),
    ]

    if len(records) > 1:
        status_counts = {}
        class_counts = {}
        risk_counts = {"Low": 0, "Medium": 0, "High": 0}
        for record in records:
            status = str(record.get("status") or "Unknown")
            status_counts[status] = status_counts.get(status, 0) + 1
            classification = str(record.get("detection_status") or "NOT_ANALYZED")
            class_counts[classification] = class_counts.get(classification, 0) + 1
            try:
                score = float(record.get("risk_score") or 0)
            except (TypeError, ValueError):
                score = 0
            bucket = "High" if score >= 70 else "Medium" if score >= 40 else "Low"
            risk_counts[bucket] += 1

        chart = Drawing(180, 110)
        bar = VerticalBarChart()
        bar.x = 30
        bar.y = 25
        bar.height = 65
        bar.width = 135
        bar.data = [tuple(status_counts.values())]
        bar.categoryAxis.categoryNames = list(status_counts.keys())
        bar.categoryAxis.labels.angle = 25
        bar.categoryAxis.labels.fontSize = 7
        bar.valueAxis.valueMin = 0
        bar.valueAxis.valueStep = 1
        bar.bars[0].fillColor = blue
        chart.add(bar)
        chart.add(String(90, 98, "Call Status Distribution", fontName="Helvetica-Bold", fontSize=9, textAnchor="middle", fillColor=navy))
        story.extend([Paragraph("Analytics", styles["VGSection"]), chart, Spacer(1, 4 * mm)])

    if len(records) == 1:
        record = records[0]
        duration_value = record.get("duration")
        duration_text = "Not available" if duration_value is None else f"{int(duration_value)}s"
        table_data = [[
            Paragraph("CALL ID", styles["VGCellHeader"]),
            Paragraph("DATE & TIME", styles["VGCellHeader"]),
            Paragraph("CUSTOMER", styles["VGCellHeader"]),
            Paragraph("DURATION", styles["VGCellHeader"]),
            Paragraph("STATUS", styles["VGCellHeader"]),
            Paragraph("VOICE RESULT", styles["VGCellHeader"]),
        ], [
            Paragraph(str(record.get("call_id") or record.get("id") or "Unavailable"), styles["VGCell"]),
            Paragraph(format_timestamp(record.get("timestamp") or record.get("created_at") or record.get("start_time")), styles["VGCell"]),
            Paragraph(str(record.get("customer_name") or record.get("caller_id") or "Unavailable"), styles["VGCell"]),
            Paragraph(duration_text, styles["VGCell"]),
            Paragraph(str(record.get("status") or "Unknown"), styles["VGCell"]),
            Paragraph(compact_classification(record.get("detection_status")), styles["VGCell"]),
        ]]
        table_widths = [38, 34, 38, 16, 24, 32]
    else:
        table_data = [[
            Paragraph("CALL ID", styles["VGCellHeader"]),
            Paragraph("DATE & TIME", styles["VGCellHeader"]),
            Paragraph("CUSTOMER", styles["VGCellHeader"]),
            Paragraph("DURATION", styles["VGCellHeader"]),
            Paragraph("STATUS", styles["VGCellHeader"]),
            Paragraph("VOICE RESULT", styles["VGCellHeader"]),
            Paragraph("RISK", styles["VGCellHeader"]),
            Paragraph("ANOMALIES", styles["VGCellHeader"]),
        ]]
        for record in records:
            duration_value = record.get("duration")
            duration_text = "Not available" if duration_value is None else f"{int(duration_value)}s"
            table_data.append([
                Paragraph(str(record.get("call_id") or record.get("id") or "Unavailable"), styles["VGCell"]),
                Paragraph(format_timestamp(record.get("timestamp") or record.get("created_at") or record.get("start_time")), styles["VGCell"]),
                Paragraph(str(record.get("customer_name") or record.get("caller_id") or "Unavailable"), styles["VGCell"]),
                Paragraph(duration_text, styles["VGCell"]),
                Paragraph(str(record.get("status") or "Unknown"), styles["VGCell"]),
                Paragraph(compact_classification(record.get("detection_status")), styles["VGCell"]),
                Paragraph("Unavailable" if record.get("risk_score") is None else format_risk(record.get("risk_score")), styles["VGCell"]),
                Paragraph("; ".join(str(item) for item in (record.get("anomalies") or [])) or "None recorded", styles["VGCell"]),
            ])
        table_widths = [27, 30, 38, 16, 20, 32, 15, 43]
        scale = available_width / sum(table_widths)
        table_widths = [width * scale for width in table_widths]
    table = Table(table_data, repeatRows=1, colWidths=[width * mm for width in table_widths])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
    ]))
    story.append(table)
    story.extend([
        Spacer(1, 5 * mm),
        Paragraph("Voice Authenticity Analysis", styles["Heading2"]),
    ])
    if len(records) == 1:
        record = records[0]
        try:
            risk = float(record.get("risk_score")) if record.get("risk_score") is not None else None
        except (TypeError, ValueError):
            risk = None
        risk_text = "Unavailable" if risk is None else f"{risk:.1f}%"
        risk_color = colors.HexColor("#16A34A") if risk is None or risk < 40 else colors.HexColor("#F59E0B") if risk < 70 else colors.HexColor("#DC2626")
        risk_value = 0 if risk is None else max(0, min(100, risk))
        indicator_width = 55 * risk_value / 100
        risk_indicator = Table([[
            Table([[""]], colWidths=[indicator_width * mm], rowHeights=[8 * mm], style=TableStyle([("BACKGROUND", (0,0),(-1,-1),risk_color)])),
        ]], colWidths=[55 * mm], rowHeights=[8 * mm], style=TableStyle([
            ("BACKGROUND", (0,0),(-1,-1),colors.HexColor("#E2E8F0")),
            ("BOX",(0,0),(-1,-1),0.5,colors.HexColor("#CBD5E1")),
            ("LEFTPADDING",(0,0),(-1,-1),0),
            ("RIGHTPADDING",(0,0),(-1,-1),0),
        ]))
        risk_bar = Table([[
            Paragraph(f"<b>Risk score</b><br/><font size='18'>{risk_text}</font>", styles["Normal"]),
            risk_indicator,
        ]], colWidths=[55 * mm, 65 * mm], style=TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TEXTCOLOR", (0, 0), (0, 0), risk_color),
        ]))
        details = Table([
            [Paragraph("<b>Voice classification</b>", styles["VGSmall"]), Paragraph(compact_classification(record.get("detection_status")), styles["VGSmall"])],
            [Paragraph("<b>Attack type</b>", styles["VGSmall"]), Paragraph(str(record.get("attack_type") or "Unavailable"), styles["VGSmall"])],
            [Paragraph("<b>Detected anomalies</b>", styles["VGSmall"]), Paragraph("; ".join(str(item) for item in (record.get("anomalies") or [])) or "None recorded", styles["VGSmall"])],
            [Paragraph("<b>Analysis timestamp</b>", styles["VGSmall"]), Paragraph(format_timestamp(record.get("detection_updated_at") or record.get("timestamp") or record.get("created_at")), styles["VGSmall"])],
        ], colWidths=[42 * mm, 140 * mm], style=TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EFF6FF")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.extend([
            risk_bar,
            Paragraph("Risk scale: 0–39 Low | 40–69 Medium | 70–100 High  •  This score is a model estimate, not a calibrated identity probability.", styles["VGSmall"]),
            Spacer(1, 4 * mm),
            details,
            Spacer(1, 4 * mm),
            Paragraph("<b>Customer Audio Evidence</b>", styles["VGSection"]),
            Paragraph("Audio Evidence Not Available - no genuine customer recording or stored evidence reference was found for this call.", styles["VGSmall"]),
            Paragraph("<b>Agent Audio Evidence</b>", styles["VGSection"]),
            Paragraph("Audio Evidence Not Available - agent audio was not analyzed in the existing live-call implementation.", styles["VGSmall"]),
        ])
    else:
        story.append(Paragraph(
            "Detector classifications are AI assessments based on available audio and are not definitive identity verification.",
            styles["VGSmall"],
        ))

    document.build(story)
    buffer.seek(0)
    return Response(
        content=buffer.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )



@router.get("/agent/overall-report")
async def agent_overall_report(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "agent":
        raise HTTPException(status_code=403, detail="Agent access required.")
    records = await call_service.fetch_authorized_call_logs(current_user)
    return _build_simple_pdf(
        "VoiceGuard AI - Agent Overall Call Report",
        f"Authenticated agent: {current_user['name']}",
        records,
        "VoiceGuard_Agent_Overall_Report.pdf",
    )


@router.get("/{call_id}/report")
async def individual_call_report(
    call_id: str,
    current_user: dict = Depends(get_current_user),
):
    if current_user["role"] != "agent":
        raise HTTPException(status_code=403, detail="Agent access required.")
    record = await call_service.fetch_call_by_id(call_id, current_user)
    if not record:
        raise HTTPException(status_code=404, detail="Call record not found or unauthorized.")
    safe_id = "".join(character for character in call_id if character.isalnum() or character in "-_")
    return _build_simple_pdf(
        "VoiceGuard AI - Individual Call Analysis Report",
        f"Call ID: {safe_id}",
        [record],
        f"VoiceGuard_Individual_Report_{safe_id}.pdf",
    )