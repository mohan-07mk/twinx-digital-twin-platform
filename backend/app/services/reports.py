"""Report generation service producing real downloadable PDF (ReportLab) and CSV files."""

import csv
from datetime import datetime, timezone
import io
from typing import Any, List, Tuple

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.models.entities import (
    AnomalyEvent,
    DiagnosticTroubleCode,
    Equipment,
    MaintenanceRecord,
    TestCase,
    TestExecution,
)


def _fetch_report_data(db: Session, report_type: str) -> Tuple[str, List[str], List[List[Any]]]:
    rt = report_type.lower()
    if rt in ("health", "equipment"):
        rows = db.query(Equipment).order_by(Equipment.id.asc()).all()
        return (
            "TWINX Equipment Health Report",
            ["Code", "Name", "Type", "Category", "Status", "Health %", "Hours", "Temp (°C)", "Vib (mm/s)", "Volt (V)"],
            [
                [
                    e.equipment_code,
                    e.name,
                    e.equipment_type,
                    e.category,
                    e.status.upper(),
                    f"{e.health_score:.1f}",
                    f"{e.operating_hours:.1f}",
                    str((e.current_parameters or {}).get("temperature", "N/A")),
                    str((e.current_parameters or {}).get("vibration", "N/A")),
                    str((e.current_parameters or {}).get("voltage", "N/A")),
                ]
                for e in rows
            ],
        )

    if rt in ("diagnostics", "dtc", "dtcs"):
        rows = db.query(DiagnosticTroubleCode).order_by(DiagnosticTroubleCode.detected_at.desc()).limit(200).all()
        return (
            "TWINX Diagnostic Trouble Codes (DTC) Report",
            ["DTC", "Description", "Severity", "Status", "Equip ID", "Source", "Detected At"],
            [
                [
                    d.dtc_code,
                    d.description[:52],
                    d.severity.upper(),
                    d.status.upper(),
                    str(d.equipment_id or "-"),
                    d.source,
                    d.detected_at.strftime("%Y-%m-%d %H:%M:%S"),
                ]
                for d in rows
            ],
        )

    if rt in ("anomaly", "anomalies"):
        rows = db.query(AnomalyEvent).order_by(AnomalyEvent.detected_at.desc()).limit(200).all()
        return (
            "TWINX AI Anomaly Detection Report",
            ["Equip ID", "Fault Class", "Score", "Severity", "Model", "Explanation", "Timestamp"],
            [
                [
                    str(a.equipment_id),
                    a.predicted_fault_category,
                    f"{a.anomaly_score:.3f}",
                    a.severity.upper(),
                    a.model_used[:26],
                    a.explanation[:48],
                    a.detected_at.strftime("%Y-%m-%d %H:%M:%S"),
                ]
                for a in rows
            ],
        )

    if rt == "maintenance":
        rows = db.query(MaintenanceRecord).order_by(MaintenanceRecord.created_at.desc()).limit(200).all()
        return (
            "TWINX Predictive Maintenance Report",
            ["Equip ID", "Health %", "Status", "Priority", "Risk", "Window", "Recommendation", "Created"],
            [
                [
                    str(m.equipment_id),
                    f"{m.health_score:.1f}",
                    m.status.upper(),
                    m.priority.upper(),
                    m.risk_level.upper(),
                    m.predicted_window,
                    m.recommendation[:55],
                    m.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                ]
                for m in rows
            ],
        )

    # tests
    rows = (
        db.query(TestExecution, TestCase)
        .join(TestCase, TestExecution.test_case_id == TestCase.id)
        .order_by(TestExecution.executed_at.desc())
        .limit(200)
        .all()
    )
    return (
        "TWINX Automated ECU Test Execution Report",
        ["Run ID", "Test Code", "Name", "Category", "Status", "Actual Result", "Duration (ms)", "Executed At"],
        [
            [
                ex.run_id,
                tc.test_code,
                tc.name[:34],
                tc.category,
                ex.status,
                ex.actual_value[:42],
                f"{ex.duration_ms:.2f}",
                ex.executed_at.strftime("%Y-%m-%d %H:%M:%S"),
            ]
            for ex, tc in rows
        ],
    )


def build_csv_report(db: Session, report_type: str) -> bytes:
    _, headers, data_rows = _fetch_report_data(db, report_type)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    writer.writerows(data_rows)
    return buf.getvalue().encode("utf-8")


def build_pdf_report(db: Session, report_type: str) -> bytes:
    title, headers, data_rows = _fetch_report_data(db, report_type)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=1.2 * cm,
        rightMargin=1.2 * cm,
        topMargin=1.2 * cm,
        bottomMargin=1.2 * cm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TwinxTitle",
        parent=styles["Heading1"],
        textColor=colors.HexColor("#0B0F14"),
        fontSize=16,
        spaceAfter=6,
    )
    meta_style = ParagraphStyle(
        "TwinxMeta",
        parent=styles["Normal"],
        textColor=colors.HexColor("#4B5563"),
        fontSize=9,
        spaceAfter=12,
    )

    elements = [
        Paragraph(title, title_style),
        Paragraph(
            f"Generated by TWINX Platform (Software Simulation Environment) • "
            f"{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')} • Records: {len(data_rows)}",
            meta_style,
        ),
    ]

    table_data = [headers] + (data_rows if data_rows else [["No records available"] + [""] * (len(headers) - 1)])
    tbl = Table(table_data, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B0F14")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#00D1FF")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("FONTSIZE", (0, 1), (-1, -1), 7.5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F6FA")]),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(tbl)
    elements.append(Spacer(1, 10))
    elements.append(
        Paragraph(
            "Disclaimer: Telemetry, CAN frames, DTCs, and ML predictions are generated from software-simulated digital twins.",
            meta_style,
        )
    )
    doc.build(elements)
    return buf.getvalue()
