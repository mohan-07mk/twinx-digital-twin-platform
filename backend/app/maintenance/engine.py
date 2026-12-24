from datetime import datetime, timezone
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.models.entities import (
    AnomalyEvent,
    DiagnosticTroubleCode,
    Equipment,
    MaintenanceRecord,
    SensorTelemetry,
)
from app.simulation.profiles import get_profile


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def compute_health_score(
    telemetry: Dict[str, Any],
    limits: Dict[str, Any],
    active_dtc_count: int = 0,
    anomaly_score: float = 0.0,
) -> float:
    """Explainable health score (0-100) derived from sensor margins, DTCs, and ML anomaly score."""
    penalty = 0.0

    def check_upper(val, warn, crit, weight):
        if val is None or warn is None or crit is None:
            return 0.0
        if val >= crit:
            return weight
        if val >= warn:
            ratio = (val - warn) / max(crit - warn, 0.001)
            return weight * (0.35 + 0.65 * ratio)
        return 0.0

    def check_lower(val, warn_low, crit_low, weight):
        if val is None or warn_low is None or crit_low is None:
            return 0.0
        if val <= crit_low:
            return weight
        if val <= warn_low:
            ratio = (warn_low - val) / max(warn_low - crit_low, 0.001)
            return weight * (0.35 + 0.65 * ratio)
        return 0.0

    t_lim = limits.get("temperature", {})
    v_lim = limits.get("vibration", {})
    vl_lim = limits.get("voltage", {})
    c_lim = limits.get("current", {})
    r_lim = limits.get("rpm", {})

    penalty += check_upper(telemetry.get("temperature"), t_lim.get("warn"), t_lim.get("crit"), 24.0)
    penalty += check_upper(telemetry.get("vibration"), v_lim.get("warn"), v_lim.get("crit"), 22.0)
    penalty += check_lower(telemetry.get("voltage"), vl_lim.get("warn_low"), vl_lim.get("crit_low"), 18.0)
    penalty += check_upper(telemetry.get("current"), c_lim.get("warn"), c_lim.get("crit"), 16.0)
    penalty += check_upper(telemetry.get("rpm"), r_lim.get("warn"), r_lim.get("crit"), 10.0)

    if telemetry.get("sensor_status") == "disconnected" or telemetry.get("temperature") is None:
        penalty += 28.0

    penalty += min(25.0, active_dtc_count * 7.5)
    penalty += min(20.0, max(0.0, anomaly_score) * 18.0)

    return round(max(5.0, min(100.0, 100.0 - penalty)), 1)


def generate_maintenance_recommendation(db: Session, equipment: Equipment, persist: bool = True) -> MaintenanceRecord:
    """Explainable predictive maintenance assessment using telemetry trends,
    operating hours, fault history, and ML anomaly events.

    Note: Does NOT claim certified remaining useful life (RUL) forecasting;
    provides heuristic risk windows suitable for engineering triage.
    """
    profile = get_profile(equipment.equipment_type)
    limits = profile["limits"]

    recent_tel = (
        db.query(SensorTelemetry)
        .filter(SensorTelemetry.equipment_id == equipment.id)
        .order_by(SensorTelemetry.timestamp.desc())
        .limit(30)
        .all()
    )
    active_dtcs = (
        db.query(DiagnosticTroubleCode)
        .filter(DiagnosticTroubleCode.equipment_id == equipment.id, DiagnosticTroubleCode.status == "active")
        .all()
    )
    recent_anomalies = (
        db.query(AnomalyEvent)
        .filter(AnomalyEvent.equipment_id == equipment.id, AnomalyEvent.is_anomaly == True)  # noqa: E712
        .order_by(AnomalyEvent.detected_at.desc())
        .limit(15)
        .all()
    )

    factors: List[str] = []
    recs: List[str] = []

    if recent_tel:
        temps = [r.temperature for r in recent_tel if r.temperature is not None]
        vibs = [r.vibration for r in recent_tel if r.vibration is not None]
        volts = [r.voltage for r in recent_tel if r.voltage is not None]
        currs = [r.current for r in recent_tel if r.current is not None]

        if temps:
            avg_t = sum(temps) / len(temps)
            if avg_t >= limits["temperature"]["warn"]:
                factors.append(f"Average temperature elevated ({avg_t:.1f}°C vs warn {limits['temperature']['warn']}°C)")
                recs.append("Inspect cooling system, heat sinks, airflow, and thermal paste/lubrication.")
            elif len(temps) >= 10 and (sum(temps[:5]) / 5) - (sum(temps[-5:]) / 5) > 6.0:
                factors.append("Upward thermal drift detected across recent telemetry window.")
                recs.append("Schedule thermal imaging check during peak load.")

        if vibs:
            avg_v = sum(vibs) / len(vibs)
            if avg_v >= limits["vibration"]["warn"]:
                factors.append(f"Sustained high vibration ({avg_v:.2f} mm/s vs warn {limits['vibration']['warn']} mm/s)")
                recs.append("Check bearing wear, shaft alignment, mounting bolts, and rotor balance.")

        if volts:
            min_vl = min(volts)
            if min_vl <= limits["voltage"].get("warn_low", -999):
                factors.append(f"Voltage sag observed (min {min_vl:.2f}V)")
                recs.append("Test power supply rail, alternator/DC-DC converter, and grounding harness.")

        if currs:
            avg_c = sum(currs) / len(currs)
            if avg_c >= limits["current"]["warn"]:
                factors.append(f"Elevated average current draw ({avg_c:.1f}A vs warn {limits['current']['warn']}A)")
                recs.append("Inspect mechanical load drag, phase resistance, or winding insulation.")

        disc = sum(1 for r in recent_tel if r.sensor_status == "disconnected" or r.temperature is None)
        if disc > 0:
            factors.append(f"Sensor disconnection detected in {disc}/{len(recent_tel)} recent samples.")
            recs.append("Verify sensor harness continuity, connector pins, and ADC reference rail.")

    if active_dtcs:
        codes = ", ".join(sorted({d.dtc_code for d in active_dtcs}))
        factors.append(f"{len(active_dtcs)} active DTC(s): {codes}")
        recs.append("Run automated ECU validation suite and clear DTCs only after root-cause repair.")

    if recent_anomalies:
        top_cat = recent_anomalies[0].predicted_fault_category
        factors.append(f"{len(recent_anomalies)} recent ML anomaly event(s); latest class: {top_cat}")

    if equipment.operating_hours > 2500:
        factors.append(f"High cumulative operating hours ({equipment.operating_hours:.0f} h).")
        recs.append("Review preventive maintenance checklist for high-hour components.")

    health = float(equipment.health_score)
    if health < 55.0 or any(d.severity == "critical" for d in active_dtcs):
        status = "critical"
        priority = "urgent"
        risk_level = "severe"
        window = "Immediate (0–24 hours)"
    elif health < 80.0 or len(active_dtcs) > 0 or len(recent_anomalies) >= 3:
        status = "warning"
        priority = "high" if health < 68.0 else "medium"
        risk_level = "high" if health < 68.0 else "moderate"
        window = "Within 3–7 days"
    else:
        status = "healthy"
        priority = "low"
        risk_level = "low"
        window = "Routine (30+ days)"
        if not factors:
            factors.append("All monitored sensors within nominal engineering thresholds.")
        if not recs:
            recs.append("Continue automated telemetry monitoring and scheduled quarterly inspection.")

    record = MaintenanceRecord(
        equipment_id=equipment.id,
        health_score=round(health, 1),
        status=status,
        priority=priority,
        risk_level=risk_level,
        predicted_window=window,
        recommendation=" ".join(recs),
        contributing_factors=factors,
        resolved=False,
        created_at=utcnow(),
    )
    if persist:
        db.add(record)
        db.commit()
        db.refresh(record)
    return record
