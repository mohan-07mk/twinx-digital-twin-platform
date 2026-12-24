"""Digital Twin Simulation Engine managing background telemetry loop."""

import asyncio
from datetime import datetime, timezone
import threading
from typing import Any, Awaitable, Callable, Dict, List, Optional

from sqlalchemy.orm import Session

from app.ai.service import ai_service
from app.can.simulator import can_simulator
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.logging import logger
from app.diagnostics.engine import evaluate_diagnostics
from app.ecu.manager import sync_ecu_from_telemetry
from app.maintenance.engine import compute_health_score
from app.models.entities import (
    AnomalyEvent,
    DiagnosticTroubleCode,
    Equipment,
    FaultInjection,
    SensorTelemetry,
    Simulation,
)
from app.simulation.profiles import get_profile, get_scenario
from app.simulation.sensor_simulator import SensorSimulator


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


Broadcaster = Callable[[Dict[str, Any]], Awaitable[None]]


class DigitalTwinEngine:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.sensor_sim = SensorSimulator()
        self._task: Optional[asyncio.Task] = None
        self._stop_event = asyncio.Event()
        self._broadcaster: Optional[Broadcaster] = None
        self._global_tick = 0
        self._lock = threading.RLock()

    def set_broadcaster(self, broadcaster: Broadcaster) -> None:
        self._broadcaster = broadcaster

    async def start_background_loop(self) -> None:
        if self._task is not None and not self._task.done():
            return
        self._stop_event.clear()
        self._task = asyncio.create_task(self._loop(), name="twinx-sim-loop")
        logger.info("Digital Twin background simulation loop started.")

    async def stop_background_loop(self) -> None:
        self._stop_event.set()
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        logger.info("Digital Twin background simulation loop stopped.")

    async def _loop(self) -> None:
        interval = max(0.5, float(self.settings.SIMULATION_DEFAULT_INTERVAL_SEC))
        while not self._stop_event.is_set():
            try:
                payload = await asyncio.to_thread(self.step_all_running)
                if payload and self._broadcaster:
                    await self._broadcaster(payload)
            except Exception as exc:
                logger.error("Simulation loop error: %s", exc)
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=interval)
            except asyncio.TimeoutError:
                pass

    def step_equipment(self, db: Session, equipment: Equipment, sim: Simulation) -> Dict[str, Any]:
        """Execute a single simulation tick for one piece of equipment."""
        profile = get_profile(equipment.equipment_type)
        limits = profile["limits"]

        active_faults_rows = (
            db.query(FaultInjection)
            .filter(FaultInjection.equipment_id == equipment.id, FaultInjection.active == True)  # noqa: E712
            .all()
        )
        active_faults = [
            {"fault_type": f.fault_type, "severity": f.severity, "parameters": f.parameters}
            for f in active_faults_rows
        ]
        active_fault_types = [f["fault_type"] for f in active_faults]

        mode = "fault" if active_fault_types else sim.mode
        values = self.sensor_sim.generate(
            equipment_id=equipment.id,
            equipment_type=equipment.equipment_type,
            profile=profile,
            mode=mode,
            speed=sim.speed,
            active_faults=active_faults,
            tick=sim.ticks_executed,
        )

        # Diagnostics engine
        diag = evaluate_diagnostics(
            db, equipment.id, equipment.equipment_type, values, limits, active_fault_types
        )

        # AI / ML anomaly detection
        ai_result = ai_service.predict(equipment.id, values, profile)
        is_anomaly = bool(ai_result["is_anomaly"] or diag["severity"] != "healthy")

        # Persist significant anomalies (throttle identical repeats slightly so DB stays lean)
        if ai_result["is_anomaly"] and (sim.ticks_executed % 3 == 0 or diag["triggered_dtcs"]):
            db.add(
                AnomalyEvent(
                    equipment_id=equipment.id,
                    is_anomaly=True,
                    predicted_fault_category=ai_result["predicted_fault_category"],
                    anomaly_score=ai_result["anomaly_score"],
                    confidence=ai_result["confidence"],
                    severity=ai_result["severity"],
                    model_used=ai_result["model_used"],
                    explanation=ai_result["explanation"],
                    abnormal_parameters=ai_result["abnormal_parameters"],
                    sensor_snapshot=ai_result["sensor_snapshot"],
                    detected_at=utcnow(),
                )
            )

        active_dtc_count = (
            db.query(DiagnosticTroubleCode)
            .filter(
                DiagnosticTroubleCode.equipment_id == equipment.id,
                DiagnosticTroubleCode.status == "active",
            )
            .count()
        )
        health = compute_health_score(
            values, limits, active_dtc_count=active_dtc_count,
            anomaly_score=ai_result["anomaly_score"] if ai_result["is_anomaly"] else 0.0,
        )

        # Update equipment record
        equipment.health_score = health
        equipment.operating_hours = round(equipment.operating_hours + (sim.speed / 3600.0), 4)
        equipment.current_parameters = {
            **values,
            "active_faults": active_fault_types,
            "last_prediction": ai_result["predicted_fault_category"],
            "anomaly_score": ai_result["anomaly_score"],
        }
        if health < 55.0 or diag["severity"] == "critical" or "can_comm_failure" in active_fault_types:
            equipment.status = "critical"
        elif health < 80.0 or diag["severity"] == "warning" or active_fault_types:
            equipment.status = "warning"
        else:
            equipment.status = "online"

        # Save telemetry row
        tel_row = SensorTelemetry(
            equipment_id=equipment.id,
            timestamp=utcnow(),
            temperature=values["temperature"],
            vibration=values["vibration"],
            voltage=values["voltage"],
            current=values["current"],
            rpm=values["rpm"],
            pressure=values["pressure"],
            speed=values["speed"],
            battery_soc=values["battery_soc"],
            health_score=health,
            operating_mode=mode,
            sensor_status=values["sensor_status"],
            is_anomaly=is_anomaly,
        )
        db.add(tel_row)

        # Virtual CAN frames & ECU signal sync
        can_frames = can_simulator.emit_periodic_frames(
            db, equipment.equipment_type, values, active_fault_types, source_key=equipment.equipment_code
        )
        sync_ecu_from_telemetry(db, equipment.id, values, active_fault_types, limits)

        sim.ticks_executed += 1
        sim.updated_at = utcnow()

        # Retention pruning every 50 ticks
        if sim.ticks_executed % 50 == 0:
            self._prune_telemetry(db, equipment.id)
            can_simulator.prune_history(db)

        return {
            "equipment_id": equipment.id,
            "equipment_code": equipment.equipment_code,
            "equipment_name": equipment.name,
            "equipment_type": equipment.equipment_type,
            "category": equipment.category,
            "status": equipment.status,
            "health_score": health,
            "mode": mode,
            "sim_state": sim.state,
            "ticks": sim.ticks_executed,
            "telemetry": values,
            "is_anomaly": is_anomaly,
            "ai_prediction": {
                "category": ai_result["predicted_fault_category"],
                "score": ai_result["anomaly_score"],
                "severity": ai_result["severity"],
            },
            "active_faults": active_fault_types,
            "triggered_dtcs": diag["triggered_dtcs"],
            "can_frames": can_frames,
            "timestamp": tel_row.timestamp.isoformat(),
        }

    def step_all_running(self) -> Optional[Dict[str, Any]]:
        with self._lock:
            self._global_tick += 1
            db = SessionLocal()
            try:
                running_sims = db.query(Simulation).filter(Simulation.state == "running").all()
                if not running_sims:
                    return None
                updates = []
                for sim in running_sims:
                    eq = db.query(Equipment).filter(Equipment.id == sim.equipment_id).first()
                    if not eq:
                        continue
                    updates.append(self.step_equipment(db, eq, sim))
                db.commit()
                return {
                    "type": "telemetry_batch",
                    "tick": self._global_tick,
                    "timestamp": utcnow().isoformat(),
                    "updates": updates,
                }
            except Exception as exc:
                db.rollback()
                logger.error("Error during simulation tick: %s", exc)
                return None
            finally:
                db.close()

    def _prune_telemetry(self, db: Session, equipment_id: int) -> None:
        max_rows = self.settings.TELEMETRY_RETENTION_ROWS_PER_EQUIPMENT
        count = db.query(SensorTelemetry).filter(SensorTelemetry.equipment_id == equipment_id).count()
        if count > max_rows:
            excess = count - max_rows
            old_ids = [
                r[0]
                for r in db.query(SensorTelemetry.id)
                .filter(SensorTelemetry.equipment_id == equipment_id)
                .order_by(SensorTelemetry.timestamp.asc())
                .limit(excess)
                .all()
            ]
            if old_ids:
                db.query(SensorTelemetry).filter(SensorTelemetry.id.in_(old_ids)).delete(
                    synchronize_session=False
                )

    def reset_equipment(self, db: Session, equipment: Equipment, sim: Simulation) -> None:
        profile = get_profile(equipment.equipment_type)
        self.sensor_sim.reset_equipment(equipment.id, profile["nominal"])
        now = utcnow()
        # Clear active faults
        active_faults = (
            db.query(FaultInjection)
            .filter(FaultInjection.equipment_id == equipment.id, FaultInjection.active == True)  # noqa: E712
            .all()
        )
        for f in active_faults:
            f.active = False
            f.cleared_at = now
        # Clear active DTCs
        active_dtcs = (
            db.query(DiagnosticTroubleCode)
            .filter(
                DiagnosticTroubleCode.equipment_id == equipment.id,
                DiagnosticTroubleCode.status == "active",
            )
            .all()
        )
        for d in active_dtcs:
            d.status = "cleared"
            d.cleared_at = now

        can_simulator.set_bus_off(False, equipment.equipment_code)
        sim.mode = "normal"
        sim.active_scenario = None
        equipment.status = "online"
        equipment.health_score = 100.0
        equipment.current_parameters = {**profile["nominal"], "sensor_status": "ok", "active_faults": []}
        db.commit()

    def apply_scenario(self, db: Session, scenario_id: str, actor: str = "system") -> Dict[str, Any]:
        with self._lock:
            scenario = get_scenario(scenario_id)
            eq = (
                db.query(Equipment)
                .filter(Equipment.equipment_code == scenario["equipment_code"])
                .first()
            )
            if not eq:
                raise ValueError(f"Equipment {scenario['equipment_code']} not found for scenario")
            sim = db.query(Simulation).filter(Simulation.equipment_id == eq.id).first()
            if not sim:
                sim = Simulation(equipment_id=eq.id, state="running", mode="normal", speed=1.0)
                db.add(sim)
                db.flush()

            # Reset target cleanly before applying scenario
            self.reset_equipment(db, eq, sim)
            sim.state = "running"
            sim.mode = scenario["mode"]
            sim.active_scenario = scenario["id"]
            sim.started_at = utcnow()

            if scenario.get("fault_type"):
                db.add(
                    FaultInjection(
                        equipment_id=eq.id,
                        fault_type=scenario["fault_type"],
                        severity=float(scenario.get("severity", 0.9)),
                        active=True,
                        parameters={"scenario_id": scenario["id"]},
                        injected_by=actor,
                        injected_at=utcnow(),
                    )
                )
            db.commit()

            # Step enough rapid ticks so thermal inertia faults visibly cross warning/critical bounds immediately
            rapid_ticks = 10 if scenario.get("fault_type") in ("high_temperature", "performance_degradation") else 4
            last_update = None
            for _ in range(rapid_ticks):
                last_update = self.step_equipment(db, eq, sim)
            db.commit()
            return {"scenario": scenario, "equipment_id": eq.id, "latest_state": last_update}


twin_engine = DigitalTwinEngine()
