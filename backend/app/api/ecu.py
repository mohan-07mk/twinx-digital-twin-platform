from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.core.logging import record_audit_log
from app.ecu.manager import execute_uds_service
from app.models.entities import DiagnosticTroubleCode, ECUModule, ECUSignal, User
from app.schemas.api_schemas import DTCOut, ECUOut, ECUSignalOut, UDSRequest

router = APIRouter(prefix="/ecu", tags=["Virtual ECU"])


def _build_ecu_out(db: Session, e: ECUModule) -> ECUOut:
    cnt = (
        db.query(DiagnosticTroubleCode)
        .filter(DiagnosticTroubleCode.ecu_id == e.id, DiagnosticTroubleCode.status == "active")
        .count()
    )
    return ECUOut(
        id=e.id,
        ecu_code=e.ecu_code,
        name=e.name,
        ecu_type=e.ecu_type,
        equipment_id=e.equipment_id,
        status=e.status,
        comm_status=e.comm_status,
        diag_status=e.diag_status,
        firmware_version=e.firmware_version,
        can_tx_id=e.can_tx_id,
        last_heartbeat=e.last_heartbeat,
        active_dtc_count=cnt,
    )


@router.get("/dtcs/all", response_model=List[DTCOut])
def get_all_dtcs(
    status: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    q = db.query(DiagnosticTroubleCode)
    if status:
        q = q.filter(DiagnosticTroubleCode.status == status)
    return q.order_by(DiagnosticTroubleCode.detected_at.desc()).limit(limit).all()


@router.get("", response_model=List[ECUOut])
def list_ecus(db: Session = Depends(get_db)):
    ecus = db.query(ECUModule).order_by(ECUModule.id.asc()).all()
    return [_build_ecu_out(db, e) for e in ecus]


@router.get("/{ecu_id}", response_model=ECUOut)
def get_ecu(ecu_id: int, db: Session = Depends(get_db)):
    e = db.query(ECUModule).filter(ECUModule.id == ecu_id).first()
    if not e:
        raise HTTPException(status_code=404, detail="ECU module not found")
    return _build_ecu_out(db, e)


@router.get("/{ecu_id}/signals", response_model=List[ECUSignalOut])
def get_ecu_signals(ecu_id: int, db: Session = Depends(get_db)):
    if not db.query(ECUModule).filter(ECUModule.id == ecu_id).first():
        raise HTTPException(status_code=404, detail="ECU module not found")
    return db.query(ECUSignal).filter(ECUSignal.ecu_id == ecu_id).order_by(ECUSignal.signal_name.asc()).all()


@router.get("/{ecu_id}/dtcs", response_model=List[DTCOut])
def get_ecu_dtcs(
    ecu_id: int,
    status: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    if not db.query(ECUModule).filter(ECUModule.id == ecu_id).first():
        raise HTTPException(status_code=404, detail="ECU module not found")
    q = db.query(DiagnosticTroubleCode).filter(DiagnosticTroubleCode.ecu_id == ecu_id)
    if status:
        q = q.filter(DiagnosticTroubleCode.status == status)
    return q.order_by(DiagnosticTroubleCode.detected_at.desc()).limit(100).all()


@router.post("/{ecu_id}/clear-dtc")
def clear_ecu_dtcs(
    ecu_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "engineer")),
):
    ecu = db.query(ECUModule).filter(ECUModule.id == ecu_id).first()
    if not ecu:
        raise HTTPException(status_code=404, detail="ECU module not found")
    active = (
        db.query(DiagnosticTroubleCode)
        .filter(DiagnosticTroubleCode.ecu_id == ecu_id, DiagnosticTroubleCode.status == "active")
        .all()
    )
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    for d in active:
        d.status = "cleared"
        d.cleared_at = now
    ecu.diag_status = "healthy"
    db.commit()
    record_audit_log(
        db, "ecu_clear_dtc", "ecu", ecu.ecu_code,
        user.id, user.email,
        {"cleared_count": len(active)},
    )
    return {"message": f"Cleared {len(active)} DTC(s) on {ecu.ecu_code}", "cleared_count": len(active)}


@router.post("/{ecu_id}/uds")
def send_uds_command(
    ecu_id: int,
    payload: UDSRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "engineer")),
):
    ecu = db.query(ECUModule).filter(ECUModule.id == ecu_id).first()
    if not ecu:
        raise HTTPException(status_code=404, detail="ECU module not found")
    return execute_uds_service(db, ecu, payload.service_id, payload.sub_function, payload.did)
