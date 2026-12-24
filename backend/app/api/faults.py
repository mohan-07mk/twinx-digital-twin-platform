from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.core.logging import record_audit_log
from app.models.entities import Equipment, FaultInjection, Simulation, User
from app.schemas.api_schemas import FaultInjectRequest, FaultInjectionOut, FaultResetRequest
from app.simulation.engine import twin_engine

router = APIRouter(prefix="/faults", tags=["Fault Injection"])


@router.post("/inject")
def inject_fault(
    payload: FaultInjectRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "engineer")),
):
    eq = db.query(Equipment).filter(Equipment.id == payload.equipment_id).first()
    if not eq:
        raise HTTPException(status_code=404, detail="Equipment not found")
    sim = db.query(Simulation).filter(Simulation.equipment_id == eq.id).first()
    if not sim:
        sim = Simulation(equipment_id=eq.id, state="running", mode="fault", speed=1.0)
        db.add(sim)
        db.flush()

    fi = FaultInjection(
        equipment_id=eq.id,
        fault_type=payload.fault_type,
        severity=payload.severity,
        active=True,
        parameters=payload.parameters,
        injected_by=user.email,
        injected_at=datetime.now(timezone.utc).replace(tzinfo=None),
    )
    db.add(fi)
    sim.state = "running"
    sim.mode = "fault"
    db.commit()
    db.refresh(fi)

    # Execute 3 immediate ticks under simulation lock so state reacts deterministically
    latest_tick = None
    with twin_engine._lock:
        for _ in range(3):
            latest_tick = twin_engine.step_equipment(db, eq, sim)
        db.commit()

    record_audit_log(
        db, "fault_inject", "fault", fi.id,
        user.id, user.email,
        {"equipment_id": eq.id, "fault_type": payload.fault_type, "severity": payload.severity},
    )
    return {
        "fault": FaultInjectionOut.model_validate(fi),
        "simulation_update": latest_tick,
    }


@router.post("/reset")
def reset_faults(
    payload: FaultResetRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "engineer")),
):
    with twin_engine._lock:
        if payload.equipment_id is not None:
            eq = db.query(Equipment).filter(Equipment.id == payload.equipment_id).first()
            if not eq:
                raise HTTPException(status_code=404, detail="Equipment not found")
            sim = db.query(Simulation).filter(Simulation.equipment_id == eq.id).first()
            if sim:
                twin_engine.reset_equipment(db, eq, sim)
            count = 1
        else:
            eqs = db.query(Equipment).all()
            for eq in eqs:
                sim = db.query(Simulation).filter(Simulation.equipment_id == eq.id).first()
                if sim:
                    twin_engine.reset_equipment(db, eq, sim)
            count = len(eqs)

    record_audit_log(
        db, "fault_reset", "fault", payload.equipment_id or "all",
        user.id, user.email,
    )
    return {"message": f"Cleared active faults and reset {count} equipment unit(s)"}


@router.get("/history", response_model=List[FaultInjectionOut])
def fault_history(
    equipment_id: Optional[int] = Query(default=None),
    active_only: bool = Query(default=False),
    limit: int = Query(default=80, ge=1, le=300),
    db: Session = Depends(get_db),
):
    q = db.query(FaultInjection)
    if equipment_id is not None:
        q = q.filter(FaultInjection.equipment_id == equipment_id)
    if active_only:
        q = q.filter(FaultInjection.active == True)  # noqa: E712
    return q.order_by(FaultInjection.injected_at.desc()).limit(limit).all()
