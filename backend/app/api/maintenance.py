from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.maintenance.engine import generate_maintenance_recommendation
from app.models.entities import Equipment, MaintenanceRecord, User
from app.schemas.api_schemas import MaintenanceRecommendRequest, MaintenanceRecordOut

router = APIRouter(prefix="/maintenance", tags=["Predictive Maintenance"])


@router.get("", response_model=List[MaintenanceRecordOut])
def list_maintenance(
    equipment_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    """Return latest maintenance assessment per equipment (or full for one)."""
    if equipment_id is not None:
        return (
            db.query(MaintenanceRecord)
            .filter(MaintenanceRecord.equipment_id == equipment_id)
            .order_by(MaintenanceRecord.created_at.desc())
            .limit(25)
            .all()
        )
    all_eq = db.query(Equipment).order_by(Equipment.id.asc()).all()
    latest = []
    for eq in all_eq:
        rec = (
            db.query(MaintenanceRecord)
            .filter(MaintenanceRecord.equipment_id == eq.id)
            .order_by(MaintenanceRecord.created_at.desc())
            .first()
        )
        if not rec:
            rec = generate_maintenance_recommendation(db, eq, persist=True)
        latest.append(rec)
    return latest


@router.post("/recommend", response_model=MaintenanceRecordOut)
def recommend_maintenance(
    payload: MaintenanceRecommendRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "engineer")),
):
    eq = db.query(Equipment).filter(Equipment.id == payload.equipment_id).first()
    if not eq:
        raise HTTPException(status_code=404, detail="Equipment not found")
    return generate_maintenance_recommendation(db, eq, persist=True)


@router.get("/history", response_model=List[MaintenanceRecordOut])
def maintenance_history(
    limit: int = Query(default=60, ge=1, le=300),
    db: Session = Depends(get_db),
):
    return (
        db.query(MaintenanceRecord)
        .order_by(MaintenanceRecord.created_at.desc())
        .limit(limit)
        .all()
    )


@router.post("/{record_id}/resolve")
def resolve_maintenance(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "engineer")),
):
    rec = db.query(MaintenanceRecord).filter(MaintenanceRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Maintenance record not found")
    rec.resolved = True
    db.commit()
    return {"message": "Maintenance record marked resolved", "id": record_id}
