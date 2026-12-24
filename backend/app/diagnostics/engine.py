from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models.entities import DiagnosticTroubleCode, ECUModule, SystemAlert


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


# Standard OBD-II inspired & manufacturer-specific simulated DTC definitions
DTC_CATALOG: Dict[str, Tuple[str, str]] = {
    "P0113": ("Intake Air / Temperature Sensor Circuit High (Simulated Open Circuit)", "critical"),
    "P0217": ("Engine / Drive Motor Over-Temperature Condition", "critical"),
    "P0300": ("Random/Multiple Cylinder Misfire or Severe Harmonic Vibration", "warning"),
    "P0562": ("System Voltage Low", "critical"),
    "P0171": ("System Too Lean / Abnormal Operating Pressure", "warning"),
    "P0606": ("ECU Processor / Communication Timeout (Simulated)", "critical"),
    "U0100": ("Lost Communication with ECU / CAN Bus Off (Simulated)", "critical"),
    "C1201": ("Industrial Drive Excessive Vibration Signature (Custom TWINX DTC)", "critical"),
    "B2100": ("Battery Pack Over-Current Discharge Anomaly (Custom TWINX DTC)", "critical"),
    "P1500": ("Abnormal RPM Overspeed / Drive Regulation Fault (Custom TWINX DTC)", "warning"),
    "P1800": ("Gradual Equipment Degradation Threshold Exceeded (Custom TWINX DTC)", "warning"),
}


def _create_dtc_if_not_active(
    db: Session,
    dtc_code: str,
    equipment_id: int,
    ecu_id: Optional[int],
    details: Dict[str, Any],
    override_severity: Optional[str] = None,
) -> Optional[DiagnosticTroubleCode]:
    existing = (
        db.query(DiagnosticTroubleCode)
        .filter(
            DiagnosticTroubleCode.equipment_id == equipment_id,
            DiagnosticTroubleCode.dtc_code == dtc_code,
            DiagnosticTroubleCode.status == "active",
        )
        .first()
    )
    if existing:
        existing.details = details
        return None

    desc, default_sev = DTC_CATALOG.get(dtc_code, ("Simulated Diagnostic Fault", "warning"))
    sev = override_severity or default_sev
    dtc = DiagnosticTroubleCode(
        dtc_code=dtc_code,
        description=desc,
        severity=sev,
        status="active",
        equipment_id=equipment_id,
        ecu_id=ecu_id,
        source="diagnostics_engine",
        details=details,
        detected_at=utcnow(),
    )
    db.add(dtc)
    db.flush()

    # Also raise a system alert (avoid spamming duplicate unacked alerts)
    existing_alert = (
        db.query(SystemAlert)
        .filter(
            SystemAlert.equipment_id == equipment_id,
            SystemAlert.alert_type == f"DTC_{dtc_code}",
            SystemAlert.acknowledged == False,  # noqa: E712
        )
        .first()
    )
    if not existing_alert:
        db.add(
            SystemAlert(
                equipment_id=equipment_id,
                alert_type=f"DTC_{dtc_code}",
                severity=sev,
                title=f"DTC {dtc_code}: {desc[:70]}",
                message=f"Detected on equipment #{equipment_id}. Details: {details}",
                created_at=utcnow(),
            )
        )
    return dtc


def evaluate_diagnostics(
    db: Session,
    equipment_id: int,
    equipment_type: str,
    telemetry: Dict[str, Any],
    limits: Dict[str, Any],
    active_fault_types: List[str],
) -> Dict[str, Any]:
    """Rule-based diagnostic engine that checks sensor limits, fault injections,
    generates DTCs, and returns structured diagnostic findings.
    """
    primary_ecu = db.query(ECUModule).filter(ECUModule.equipment_id == equipment_id).first()
    ecu_id = primary_ecu.id if primary_ecu else None

    findings: List[str] = []
    triggered_dtcs: List[str] = []
    severity = "healthy"

    def escalate(level: str) -> None:
        nonlocal severity
        order = {"healthy": 0, "warning": 1, "critical": 2}
        if order.get(level, 0) > order.get(severity, 0):
            severity = level

    # 1. Sensor disconnection
    if telemetry.get("sensor_status") == "disconnected" or telemetry.get("temperature") is None:
        escalate("critical")
        findings.append("Temperature sensor open-circuit / disconnected.")
        triggered_dtcs.append("P0113")
        _create_dtc_if_not_active(
            db, "P0113", equipment_id, ecu_id, {"reason": "temperature_sensor_disconnected"}
        )

    # 2. CAN / ECU comms
    if "can_comm_failure" in active_fault_types:
        escalate("critical")
        findings.append("Simulated CAN bus-off interruption detected.")
        triggered_dtcs.append("U0100")
        _create_dtc_if_not_active(
            db, "U0100", equipment_id, ecu_id, {"reason": "can_bus_off_interruption"}
        )

    if "ecu_timeout" in active_fault_types:
        escalate("critical")
        findings.append("ECU heartbeat response timeout exceeded.")
        triggered_dtcs.append("P0606")
        _create_dtc_if_not_active(
            db, "P0606", equipment_id, ecu_id, {"reason": "ecu_communication_timeout"}
        )

    # 3. Temperature threshold
    temp = telemetry.get("temperature")
    t_lim = limits.get("temperature", {})
    if temp is not None:
        if temp >= t_lim.get("crit", 999):
            escalate("critical")
            findings.append(f"Critical temperature {temp}°C >= limit {t_lim['crit']}°C.")
            triggered_dtcs.append("P0217")
            _create_dtc_if_not_active(
                db, "P0217", equipment_id, ecu_id, {"temperature": temp, "limit": t_lim["crit"]}
            )
        elif temp >= t_lim.get("warn", 999):
            escalate("warning")
            findings.append(f"Elevated temperature {temp}°C >= warn {t_lim['warn']}°C.")

    # 4. Vibration threshold
    vib = telemetry.get("vibration")
    v_lim = limits.get("vibration", {})
    if vib is not None:
        if vib >= v_lim.get("crit", 999):
            escalate("critical")
            code = "C1201" if equipment_type.startswith("industrial") else "P0300"
            findings.append(f"Critical vibration {vib} mm/s >= limit {v_lim['crit']} mm/s.")
            triggered_dtcs.append(code)
            _create_dtc_if_not_active(
                db, code, equipment_id, ecu_id, {"vibration": vib, "limit": v_lim["crit"]}, "critical"
            )
        elif vib >= v_lim.get("warn", 999):
            escalate("warning")
            findings.append(f"High vibration {vib} mm/s >= warn {v_lim['warn']} mm/s.")

    # 5. Voltage threshold
    volt = telemetry.get("voltage")
    vl_lim = limits.get("voltage", {})
    if volt is not None:
        crit_low = vl_lim.get("crit_low")
        warn_low = vl_lim.get("warn_low")
        if crit_low is not None and volt <= crit_low:
            escalate("critical")
            findings.append(f"Critical low voltage {volt}V <= {crit_low}V.")
            triggered_dtcs.append("P0562")
            _create_dtc_if_not_active(
                db, "P0562", equipment_id, ecu_id, {"voltage": volt, "limit_low": crit_low}
            )
        elif warn_low is not None and volt <= warn_low:
            escalate("warning")
            findings.append(f"Low voltage warning {volt}V <= {warn_low}V.")

    # 6. Current threshold
    curr = telemetry.get("current")
    c_lim = limits.get("current", {})
    if curr is not None:
        if curr >= c_lim.get("crit", 9999):
            escalate("critical")
            findings.append(f"Excessive current {curr}A >= limit {c_lim['crit']}A.")
            triggered_dtcs.append("B2100")
            _create_dtc_if_not_active(
                db, "B2100", equipment_id, ecu_id, {"current": curr, "limit": c_lim["crit"]}
            )
        elif curr >= c_lim.get("warn", 9999):
            escalate("warning")
            findings.append(f"High current draw {curr}A >= warn {c_lim['warn']}A.")

    # 7. RPM threshold
    rpm = telemetry.get("rpm")
    r_lim = limits.get("rpm", {})
    if rpm is not None:
        if rpm >= r_lim.get("crit", 99999):
            escalate("warning")
            findings.append(f"Abnormal RPM {rpm} >= limit {r_lim['crit']}.")
            triggered_dtcs.append("P1500")
            _create_dtc_if_not_active(
                db, "P1500", equipment_id, ecu_id, {"rpm": rpm, "limit": r_lim["crit"]}
            )

    # 8. Degradation
    if "performance_degradation" in active_fault_types:
        escalate("warning")
        findings.append("Progressive performance degradation pattern detected.")
        triggered_dtcs.append("P1800")
        _create_dtc_if_not_active(
            db, "P1800", equipment_id, ecu_id, {"reason": "degradation_trend"}
        )

    return {
        "severity": severity,
        "findings": findings,
        "triggered_dtcs": triggered_dtcs,
    }
