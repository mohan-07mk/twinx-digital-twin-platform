"""Virtual ECU Manager (ECU, BMS, BCM) with documented UDS-style subset.

Note: Implements a software-simulated subset of UDS-style services
(0x10 DiagnosticSessionControl, 0x14 ClearDiagnosticInformation,
0x19 ReadDTCInformation, 0x22 ReadDataByIdentifier, 0x3E TesterPresent).
Does NOT claim full ISO 14229 compliance.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.can.simulator import can_simulator
from app.models.entities import DiagnosticTroubleCode, ECUModule, ECUSignal


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def sync_ecu_from_telemetry(
    db: Session,
    equipment_id: int,
    telemetry: Dict[str, Any],
    active_fault_types: List[str],
    sensor_limits: Dict[str, Any],
) -> None:
    ecus = db.query(ECUModule).filter(ECUModule.equipment_id == equipment_id).all()
    if not ecus:
        return

    now = utcnow()
    for ecu in ecus:
        # Handle simulated communication / timeout faults
        if "can_comm_failure" in active_fault_types:
            ecu.comm_status = "bus_off"
            ecu.status = "offline"
            ecu.diag_status = "fault"
            continue
        if "ecu_timeout" in active_fault_types:
            ecu.comm_status = "timeout"
            ecu.status = "timeout"
            ecu.diag_status = "fault"
            continue

        ecu.comm_status = "online"
        ecu.status = "active" if not active_fault_types else "degraded"
        ecu.last_heartbeat = now

        active_dtc_count = (
            db.query(DiagnosticTroubleCode)
            .filter(DiagnosticTroubleCode.ecu_id == ecu.id, DiagnosticTroubleCode.status == "active")
            .count()
        )
        if active_dtc_count > 0:
            ecu.diag_status = "fault"
        elif active_fault_types:
            ecu.diag_status = "warning"
        else:
            ecu.diag_status = "healthy"

        # Update ECU signals mapped from telemetry
        signal_map: Dict[str, tuple[Optional[float], str, Optional[float], Optional[float]]] = {}
        if ecu.ecu_type == "ECU":
            signal_map = {
                "EngineRPM": (telemetry.get("rpm"), "RPM", 600.0, 6200.0),
                "CoolantTemp": (telemetry.get("temperature"), "°C", 20.0, 112.0),
                "OilPressure": (telemetry.get("pressure"), "Bar", 1.4, 7.2),
                "SystemVoltage": (telemetry.get("voltage"), "V", 11.2, 15.4),
                "LoadCurrent": (telemetry.get("current"), "A", 0.0, 84.0),
                "VibrationLevel": (telemetry.get("vibration"), "mm/s", 0.0, 7.8),
            }
        elif ecu.ecu_type == "BMS":
            signal_map = {
                "BatteryVoltage": (telemetry.get("voltage"), "V", 325.0, 428.0),
                "BatteryCurrent": (telemetry.get("current"), "A", -180.0, 210.0),
                "BatterySOC": (telemetry.get("battery_soc"), "%", 12.0, 100.0),
                "PackTemp": (telemetry.get("temperature"), "°C", 0.0, 58.0),
                "CellImbalance": (
                    0.09 if "high_current" in active_fault_types else 0.02,
                    "V",
                    0.0,
                    0.06,
                ),
            }
        else:  # BCM
            signal_map = {
                "VehicleSpeed": (telemetry.get("speed"), "km/h", 0.0, 180.0),
                "SupplyVoltage": (telemetry.get("voltage"), "V", 11.2, 15.4),
                "ChassisVibration": (telemetry.get("vibration"), "mm/s", 0.0, 7.8),
                "CabinTemp": (telemetry.get("temperature"), "°C", 10.0, 85.0),
            }

        existing = {s.signal_name: s for s in db.query(ECUSignal).filter(ECUSignal.ecu_id == ecu.id).all()}
        for name, (val, unit, smin, smax) in signal_map.items():
            if val is None:
                status = "fault"
                num_val = -999.0
            else:
                num_val = float(val)
                if (smin is not None and num_val < smin) or (smax is not None and num_val > smax):
                    status = "out_of_range"
                else:
                    status = "valid"

            if name in existing:
                sig = existing[name]
                sig.value = round(num_val, 3)
                sig.status = status
                sig.updated_at = now
            else:
                db.add(
                    ECUSignal(
                        ecu_id=ecu.id,
                        signal_name=name,
                        value=round(num_val, 3),
                        unit=unit,
                        min_value=smin,
                        max_value=smax,
                        status=status,
                        updated_at=now,
                    )
                )


def execute_uds_service(
    db: Session, ecu: ECUModule, service_id: str, sub_function: Optional[str] = None, did: Optional[str] = None
) -> Dict[str, Any]:
    """Simulate a documented subset of UDS-style diagnostic services."""
    sid = service_id.strip().lower()
    if sid not in ("0x10", "0x14", "0x19", "0x22", "0x3e"):
        return {
            "positive_response": False,
            "response_sid": "0x7F",
            "nrc": "0x11",
            "description": f"Service {service_id} not supported in simulated UDS subset",
            "ecu_code": ecu.ecu_code,
            "simulated_only": True,
        }

    if ecu.comm_status in ("bus_off", "timeout"):
        return {
            "positive_response": False,
            "response_sid": "0x7F",
            "nrc": "0x78_TIMEOUT",
            "description": f"No response from {ecu.ecu_code} ({ecu.comm_status})",
            "ecu_code": ecu.ecu_code,
            "simulated_only": True,
        }

    if sid == "0x10":
        session_name = "extendedDiagnosticSession" if sub_function == "0x03" else "defaultSession"
        return {
            "positive_response": True,
            "response_sid": "0x50",
            "service": "DiagnosticSessionControl",
            "session": session_name,
            "ecu_code": ecu.ecu_code,
            "simulated_only": True,
        }

    if sid == "0x3e":
        ecu.last_heartbeat = utcnow()
        db.commit()
        return {
            "positive_response": True,
            "response_sid": "0x7E",
            "service": "TesterPresent",
            "message": "ECU heartbeat confirmed",
            "ecu_code": ecu.ecu_code,
            "simulated_only": True,
        }

    if sid == "0x19":
        dtcs = (
            db.query(DiagnosticTroubleCode)
            .filter(DiagnosticTroubleCode.ecu_id == ecu.id, DiagnosticTroubleCode.status == "active")
            .all()
        )
        can_simulator.transmit(
            db,
            0x400,
            signals={
                "ServiceID": 0x59,
                "SubFunction": 0x02,
                "DTCCodeHigh": len(dtcs),
                "DTCCodeLow": 0,
                "DTCStatus": 0x08 if dtcs else 0x00,
                "Severity": 2 if any(d.severity == "critical" for d in dtcs) else (1 if dtcs else 0),
                "PayloadByte6": 0,
                "PayloadByte7": 0,
            },
            source_node=ecu.ecu_type,
        )
        db.commit()
        return {
            "positive_response": True,
            "response_sid": "0x59",
            "service": "ReadDTCInformation",
            "dtc_count": len(dtcs),
            "dtcs": [
                {"code": d.dtc_code, "description": d.description, "severity": d.severity, "status": d.status}
                for d in dtcs
            ],
            "ecu_code": ecu.ecu_code,
            "simulated_only": True,
        }

    if sid == "0x14":
        now = utcnow()
        cleared = (
            db.query(DiagnosticTroubleCode)
            .filter(DiagnosticTroubleCode.ecu_id == ecu.id, DiagnosticTroubleCode.status == "active")
            .all()
        )
        for d in cleared:
            d.status = "cleared"
            d.cleared_at = now
        ecu.diag_status = "healthy"
        db.commit()
        return {
            "positive_response": True,
            "response_sid": "0x54",
            "service": "ClearDiagnosticInformation",
            "cleared_count": len(cleared),
            "ecu_code": ecu.ecu_code,
            "simulated_only": True,
        }

    # 0x22 ReadDataByIdentifier
    did_key = (did or "0xF190").upper()
    signals = {s.signal_name: {"value": s.value, "unit": s.unit, "status": s.status} for s in ecu.signals}
    did_map = {
        "0XF190": {"name": "SimulatedVIN", "value": f"TWINXSIM{ecu.id:09d}"},
        "0XF189": {"name": "FirmwareVersion", "value": ecu.firmware_version},
        "0XF100": {"name": "LiveSignals", "value": signals},
    }
    data = did_map.get(did_key, {"name": "LiveSignals", "value": signals})
    return {
        "positive_response": True,
        "response_sid": "0x62",
        "service": "ReadDataByIdentifier",
        "did": did_key,
        "data": data,
        "ecu_code": ecu.ecu_code,
        "simulated_only": True,
    }
