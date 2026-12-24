from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.core.logging import record_audit_log
from app.models.entities import Equipment, EquipmentConfiguration, Simulation, User
from app.schemas.api_schemas import EquipmentCreate, EquipmentOut, EquipmentUpdate
from app.simulation.profiles import get_profile, load_equipment_profiles

router = APIRouter(prefix="/equipment", tags=["Equipment"])


@router.get("/profiles")
def list_profiles():
    return load_equipment_profiles()


@router.get("", response_model=List[EquipmentOut])
def list_equipment(
    category: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(Equipment)
    if category:
        q = q.filter(Equipment.category == category)
    return q.order_by(Equipment.id.asc()).all()


@router.get("/{equipment_id}", response_model=EquipmentOut)
def get_equipment(equipment_id: int, db: Session = Depends(get_db)):
    eq = db.query(Equipment).filter(Equipment.id == equipment_id).first()
    if not eq:
        raise HTTPException(status_code=404, detail="Equipment not found")
    return eq


@router.post("", response_model=EquipmentOut, status_code=status.HTTP_201_CREATED)
def create_equipment(
    payload: EquipmentCreate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(require_roles("admin", "engineer")),
):
    if db.query(Equipment).filter(Equipment.equipment_code == payload.equipment_code).first():
        raise HTTPException(status_code=400, detail="Equipment code already exists")
    profile = get_profile(payload.equipment_type)
    eq = Equipment(
        equipment_code=payload.equipment_code.strip(),
        name=payload.name.strip(),
        equipment_type=payload.equipment_type,
        category=profile["category"],
        description=payload.description,
        status="online",
        health_score=100.0,
        operating_hours=0.0,
        current_parameters={**profile["nominal"], "sensor_status": "ok", "active_faults": []},
    )
    db.add(eq)
    db.flush()
    db.add(
        EquipmentConfiguration(
            equipment_id=eq.id,
            sampling_interval_sec=payload.sampling_interval_sec,
            simulation_speed=1.0,
            operating_mode="normal",
            nominal_values=profile["nominal"],
            sensor_limits=profile["limits"],
            noise_config=profile["noise"],
        )
    )
    db.add(Simulation(equipment_id=eq.id, state="stopped", mode="normal", speed=1.0))
    db.commit()
    db.refresh(eq)
    record_audit_log(
        db, "equipment_create", "equipment", eq.id,
        current_user.id if current_user else None,
        current_user.email if current_user else "system",
        {"code": eq.equipment_code, "type": eq.equipment_type},
    )
    return eq


@router.put("/{equipment_id}", response_model=EquipmentOut)
def update_equipment(
    equipment_id: int,
    payload: EquipmentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "engineer")),
):
    eq = db.query(Equipment).filter(Equipment.id == equipment_id).first()
    if not eq:
        raise HTTPException(status_code=404, detail="Equipment not found")
    if payload.name is not None:
        eq.name = payload.name.strip()
    if payload.description is not None:
        eq.description = payload.description
    if payload.status is not None:
        eq.status = payload.status
    if payload.sampling_interval_sec is not None and eq.configuration:
        eq.configuration.sampling_interval_sec = payload.sampling_interval_sec
    db.commit()
    db.refresh(eq)
    record_audit_log(db, "equipment_update", "equipment", eq.id, current_user.id, current_user.email)
    return eq


@router.delete("/{equipment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_equipment(
    equipment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    eq = db.query(Equipment).filter(Equipment.id == equipment_id).first()
    if not eq:
        raise HTTPException(status_code=404, detail="Equipment not found")
    code = eq.equipment_code
    db.delete(eq)
    db.commit()
    record_audit_log(
        db, "equipment_delete", "equipment", equipment_id, current_user.id, current_user.email, {"code": code}
    )
    return None
