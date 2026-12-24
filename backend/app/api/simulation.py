from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.core.logging import record_audit_log
from app.models.entities import Equipment, Simulation, User
from app.schemas.api_schemas import (
    ScenarioTriggerRequest,
    SimulationControlRequest,
    SimulationStatusOut,
)
from app.simulation.engine import twin_engine
from app.simulation.profiles import load_scenarios

router = APIRouter(prefix="/simulation", tags=["Simulation"])


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _get_target_sims(db: Session, equipment_id: Optional[int]) -> List[Simulation]:
    if equipment_id is not None:
        sim = db.query(Simulation).filter(Simulation.equipment_id == equipment_id).first()
        if not sim:
            raise HTTPException(status_code=404, detail="Simulation record not found for equipment")
        return [sim]
    return db.query(Simulation).all()


@router.get("/status", response_model=List[SimulationStatusOut])
def get_status(db: Session = Depends(get_db)):
    rows = db.query(Simulation, Equipment).join(Equipment, Simulation.equipment_id == Equipment.id).all()
    return [
        SimulationStatusOut(
            equipment_id=eq.id,
            equipment_code=eq.equipment_code,
            equipment_name=eq.name,
            state=sim.state,
            mode=sim.mode,
            speed=sim.speed,
            active_scenario=sim.active_scenario,
            ticks_executed=sim.ticks_executed,
            health_score=eq.health_score,
            status=eq.status,
            updated_at=sim.updated_at,
        )
        for sim, eq in rows
    ]


@router.post("/start")
def start_sim(
    payload: SimulationControlRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "engineer")),
):
    sims = _get_target_sims(db, payload.equipment_id)
    now = _utcnow()
    for sim in sims:
        sim.state = "running"
        sim.started_at = now
        if payload.speed is not None:
            sim.speed = payload.speed
        if payload.mode is not None:
            sim.mode = payload.mode
    db.commit()
    record_audit_log(
        db, "simulation_start", "simulation", payload.equipment_id or "all",
        user.id, user.email,
        payload.model_dump(exclude_none=True),
    )
    return {"message": f"Started {len(sims)} simulation(s)", "count": len(sims)}


@router.post("/pause")
def pause_sim(
    payload: SimulationControlRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "engineer")),
):
    sims = _get_target_sims(db, payload.equipment_id)
    for sim in sims:
        sim.state = "paused"
    db.commit()
    record_audit_log(
        db, "simulation_pause", "simulation", payload.equipment_id or "all",
        user.id, user.email,
    )
    return {"message": f"Paused {len(sims)} simulation(s)", "count": len(sims)}


@router.post("/resume")
def resume_sim(
    payload: SimulationControlRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "engineer")),
):
    sims = _get_target_sims(db, payload.equipment_id)
    for sim in sims:
        sim.state = "running"
        if payload.speed is not None:
            sim.speed = payload.speed
        if payload.mode is not None:
            sim.mode = payload.mode
    db.commit()
    record_audit_log(
        db, "simulation_resume", "simulation", payload.equipment_id or "all",
        user.id, user.email,
    )
    return {"message": f"Resumed {len(sims)} simulation(s)", "count": len(sims)}


@router.post("/stop")
def stop_sim(
    payload: SimulationControlRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "engineer")),
):
    sims = _get_target_sims(db, payload.equipment_id)
    now = _utcnow()
    for sim in sims:
        sim.state = "stopped"
        sim.stopped_at = now
    db.commit()
    record_audit_log(
        db, "simulation_stop", "simulation", payload.equipment_id or "all",
        user.id, user.email,
    )
    return {"message": f"Stopped {len(sims)} simulation(s)", "count": len(sims)}


@router.post("/reset")
def reset_sim(
    payload: SimulationControlRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "engineer")),
):
    sims = _get_target_sims(db, payload.equipment_id)
    with twin_engine._lock:
        for sim in sims:
            eq = db.query(Equipment).filter(Equipment.id == sim.equipment_id).first()
            if eq:
                twin_engine.reset_equipment(db, eq, sim)
    record_audit_log(
        db, "simulation_reset", "simulation", payload.equipment_id or "all",
        user.id, user.email,
    )
    return {"message": f"Reset {len(sims)} simulation(s) to nominal state", "count": len(sims)}


@router.post("/configure")
def configure_sim(
    payload: SimulationControlRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "engineer")),
):
    sims = _get_target_sims(db, payload.equipment_id)
    for sim in sims:
        if payload.speed is not None:
            sim.speed = payload.speed
        if payload.mode is not None:
            sim.mode = payload.mode
    db.commit()
    return {"message": f"Updated {len(sims)} simulation configuration(s)"}


@router.get("/scenarios")
def get_scenarios():
    return load_scenarios()


@router.post("/scenarios/trigger")
def trigger_scenario(
    payload: ScenarioTriggerRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "engineer")),
):
    try:
        result = twin_engine.apply_scenario(db, payload.scenario_id, actor=user.email)
        record_audit_log(
            db, "scenario_trigger", "scenario", payload.scenario_id,
            user.id, user.email, {"equipment_id": result["equipment_id"]},
        )
        return result
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
