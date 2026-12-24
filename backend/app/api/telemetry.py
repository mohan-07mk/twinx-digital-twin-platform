from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.entities import Equipment, SensorTelemetry
from app.schemas.api_schemas import TelemetryOut

router = APIRouter(prefix="/telemetry", tags=["Telemetry"])


@router.get("", response_model=List[TelemetryOut])
def latest_telemetry_all(
    limit: int = Query(default=40, ge=1, le=200),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(SensorTelemetry)
        .order_by(SensorTelemetry.timestamp.desc())
        .limit(limit)
        .all()
    )
    return list(reversed(rows))


@router.get("/history", response_model=List[TelemetryOut])
def telemetry_history(
    equipment_id: Optional[int] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    anomalies_only: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    q = db.query(SensorTelemetry)
    if equipment_id is not None:
        q = q.filter(SensorTelemetry.equipment_id == equipment_id)
    if anomalies_only:
        q = q.filter(SensorTelemetry.is_anomaly == True)  # noqa: E712
    rows = (
        q.order_by(SensorTelemetry.timestamp.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return list(reversed(rows))


@router.get("/{equipment_id}", response_model=List[TelemetryOut])
def telemetry_by_equipment(
    equipment_id: int,
    limit: int = Query(default=60, ge=1, le=300),
    db: Session = Depends(get_db),
):
    if not db.query(Equipment).filter(Equipment.id == equipment_id).first():
        raise HTTPException(status_code=404, detail="Equipment not found")
    rows = (
        db.query(SensorTelemetry)
        .filter(SensorTelemetry.equipment_id == equipment_id)
        .order_by(SensorTelemetry.timestamp.desc())
        .limit(limit)
        .all()
    )
    return list(reversed(rows))
