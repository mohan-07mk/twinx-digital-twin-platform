from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.ai.service import ai_service
from app.api.deps import require_roles
from app.core.database import get_db
from app.models.entities import AnomalyEvent, Equipment, User
from app.schemas.api_schemas import AIDetectRequest, AnomalyEventOut
from app.simulation.profiles import get_profile

router = APIRouter(prefix="/ai", tags=["AI & ML Diagnostics"])


@router.get("/model-metrics")
def get_model_metrics():
    return ai_service.get_metrics()


@router.post("/detect")
def detect_anomaly(
    payload: AIDetectRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "engineer")),
):
    eq = db.query(Equipment).filter(Equipment.id == payload.equipment_id).first()
    if not eq:
        raise HTTPException(status_code=404, detail="Equipment not found")
    profile = get_profile(eq.equipment_type)
    telemetry = payload.model_dump()
    # Fill any omitted field from current live equipment parameters
    curr = eq.current_parameters or {}
    for k in ("temperature", "vibration", "voltage", "current", "rpm", "pressure", "speed", "battery_soc"):
        if telemetry.get(k) is None and k != "temperature":
            telemetry[k] = curr.get(k)
    if telemetry.get("temperature") is None and telemetry.get("sensor_status") != "disconnected":
        telemetry["temperature"] = curr.get("temperature")

    result = ai_service.predict(eq.id, telemetry, profile)
    if result["is_anomaly"]:
        db.add(
            AnomalyEvent(
                equipment_id=eq.id,
                is_anomaly=True,
                predicted_fault_category=result["predicted_fault_category"],
                anomaly_score=result["anomaly_score"],
                confidence=result["confidence"],
                severity=result["severity"],
                model_used=result["model_used"],
                explanation=result["explanation"],
                abnormal_parameters=result["abnormal_parameters"],
                sensor_snapshot=result["sensor_snapshot"],
            )
        )
        db.commit()
    return result


@router.post("/predict")
def predict_fault(
    payload: AIDetectRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "engineer")),
):
    return detect_anomaly(payload, db, current_user)


@router.get("/anomalies", response_model=List[AnomalyEventOut])
def list_anomalies(
    equipment_id: Optional[int] = Query(default=None),
    limit: int = Query(default=80, ge=1, le=300),
    db: Session = Depends(get_db),
):
    q = db.query(AnomalyEvent)
    if equipment_id is not None:
        q = q.filter(AnomalyEvent.equipment_id == equipment_id)
    return q.order_by(AnomalyEvent.detected_at.desc()).limit(limit).all()
