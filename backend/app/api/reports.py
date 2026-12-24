from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.entities import (
    AnomalyEvent,
    AuditLog,
    DiagnosticTroubleCode,
    Equipment,
    MaintenanceRecord,
    Simulation,
    SystemAlert,
    TestExecution,
    User,
)
from app.schemas.api_schemas import AuditLogOut, SystemAlertOut
from app.services.reports import build_csv_report, build_pdf_report

router = APIRouter(tags=["Reports, Overview & Alerts"])


@router.get("/overview")
def dashboard_overview(db: Session = Depends(get_db)):
    eqs = db.query(Equipment).all()
    total_eq = len(eqs)
    online_eq = sum(1 for e in eqs if e.status != "offline")
    avg_health = round(sum(e.health_score for e in eqs) / total_eq, 1) if total_eq else 100.0
    critical_alerts = (
        db.query(SystemAlert)
        .filter(SystemAlert.severity == "critical", SystemAlert.acknowledged == False)  # noqa: E712
        .count()
    )
    active_sims = db.query(Simulation).filter(Simulation.state == "running").count()
    total_anomalies = db.query(AnomalyEvent).filter(AnomalyEvent.is_anomaly == True).count()  # noqa: E712
    pending_maint = 0
    for e in eqs:
        latest_m = (
            db.query(MaintenanceRecord)
            .filter(MaintenanceRecord.equipment_id == e.id)
            .order_by(MaintenanceRecord.created_at.desc())
            .first()
        )
        if latest_m and not latest_m.resolved and latest_m.status in ("warning", "critical"):
            pending_maint += 1
    active_dtcs = db.query(DiagnosticTroubleCode).filter(DiagnosticTroubleCode.status == "active").count()
    total_tests = db.query(TestExecution).count()
    passed_tests = db.query(TestExecution).filter(TestExecution.status == "PASS").count()

    latest_dtcs = (
        db.query(DiagnosticTroubleCode)
        .order_by(DiagnosticTroubleCode.detected_at.desc())
        .limit(8)
        .all()
    )
    latest_alerts = (
        db.query(SystemAlert)
        .order_by(SystemAlert.created_at.desc())
        .limit(8)
        .all()
    )

    return {
        "kpis": {
            "total_equipment": total_eq,
            "online_equipment": online_eq,
            "critical_alerts": critical_alerts,
            "average_health_score": avg_health,
            "active_simulations": active_sims,
            "total_anomalies": total_anomalies,
            "pending_maintenance": pending_maint,
            "active_dtcs": active_dtcs,
            "test_pass_rate": round((passed_tests / total_tests) * 100.0, 1) if total_tests else 0.0,
        },
        "latest_events": [
            {
                "id": d.id,
                "dtc_code": d.dtc_code,
                "description": d.description,
                "severity": d.severity,
                "status": d.status,
                "equipment_id": d.equipment_id,
                "detected_at": d.detected_at.isoformat(),
            }
            for d in latest_dtcs
        ],
        "latest_alerts": [
            {
                "id": a.id,
                "severity": a.severity,
                "title": a.title,
                "message": a.message,
                "acknowledged": a.acknowledged,
                "equipment_id": a.equipment_id,
                "created_at": a.created_at.isoformat(),
            }
            for a in latest_alerts
        ],
    }


@router.get("/alerts", response_model=List[SystemAlertOut])
def list_alerts(limit: int = Query(default=60, ge=1, le=200), db: Session = Depends(get_db)):
    return db.query(SystemAlert).order_by(SystemAlert.created_at.desc()).limit(limit).all()


@router.post("/alerts/{alert_id}/ack")
def acknowledge_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "engineer")),
):
    alert = db.query(SystemAlert).filter(SystemAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.acknowledged = True
    alert.acknowledged_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    return {"message": "Alert acknowledged", "id": alert_id}


@router.get("/audit-logs", response_model=List[AuditLogOut])
def list_audit_logs(
    limit: int = Query(default=80, ge=1, le=300),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    return db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()


@router.get("/reports/export")
def export_report(
    report_type: str = Query(pattern="^(health|diagnostics|anomaly|maintenance|tests)$"),
    format: str = Query(default="pdf", pattern="^(pdf|csv)$"),
    db: Session = Depends(get_db),
):
    filename = f"twinx_{report_type}_report.{format}"
    if format == "pdf":
        content = build_pdf_report(db, report_type)
        media_type = "application/pdf"
    else:
        content = build_csv_report(db, report_type)
        media_type = "text/csv"
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
