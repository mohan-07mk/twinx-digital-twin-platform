"""Software-based Virtual CAN Bus simulator.

Clearly distinguished from physical CAN hardware: uses `python-can`'s virtual interface
when installed, otherwise an internal Python frame queue.
"""

from collections import deque
from datetime import datetime, timezone
from typing import Any, Deque, Dict, List, Optional

from sqlalchemy.orm import Session

from app.can.dbc_loader import DBCDatabase
from app.core.config import get_settings
from app.core.logging import logger
from app.models.entities import CANMessage

try:
    import can  # type: ignore
    HAS_PYTHON_CAN = True
except ImportError:
    can = None
    HAS_PYTHON_CAN = False


class VirtualCANSimulator:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.dbc = DBCDatabase(self.settings.dbc_path)
        self.bus_mode = "virtual_internal"
        self._bus = None
        self._alive_counter = 0
        self._bus_off_sources: set[str] = set()
        self._recent_frames: Deque[Dict[str, Any]] = deque(maxlen=500)
        self._init_bus()

    def _init_bus(self) -> None:
        if self.settings.CAN_INTERFACE == "virtual" and HAS_PYTHON_CAN and can is not None:
            try:
                self._bus = can.interface.Bus(
                    channel=self.settings.CAN_CHANNEL,
                    interface="virtual",
                )
                self.bus_mode = "python_can_virtual"
                logger.info("Initialized python-can virtual bus on %s", self.settings.CAN_CHANNEL)
                return
            except Exception as exc:
                logger.warning("python-can virtual bus init failed (%s); using internal bus", exc)
        self.bus_mode = "virtual_internal"
        logger.info("Using pure-Python internal virtual CAN bus (software simulation)")

    def set_bus_off(self, bus_off: bool, source_key: str = "global") -> None:
        if bus_off:
            self._bus_off_sources.add(source_key)
        elif source_key == "global":
            self._bus_off_sources.clear()
        else:
            self._bus_off_sources.discard(source_key)

    @property
    def is_bus_off(self) -> bool:
        return len(self._bus_off_sources) > 0

    def status_info(self) -> Dict[str, Any]:
        return {
            "bus_mode": self.bus_mode,
            "dbc_backend": self.dbc.backend,
            "dbc_file": str(self.settings.dbc_path.name),
            "channel": self.settings.CAN_CHANNEL,
            "hardware_connected": False,
            "is_bus_off": self.is_bus_off,
            "bus_off_sources": sorted(self._bus_off_sources),
            "defined_messages": [
                {
                    "frame_id": m.frame_id,
                    "frame_id_hex": f"0x{m.frame_id:03X}",
                    "name": m.name,
                    "length": m.length,
                    "senders": m.senders,
                    "signals": [s.name for s in m.signals],
                }
                for m in self.dbc.messages
            ],
        }

    def transmit(
        self,
        db: Session,
        arbitration_id: int,
        signals: Optional[Dict[str, float]] = None,
        data_bytes: Optional[bytes] = None,
        source_node: str = "SIM",
        direction: str = "TX",
        dlc: int = 8,
        persist: bool = True,
        is_error_frame: bool = False,
    ) -> Dict[str, Any]:
        mdef = self.dbc.get_message_by_id(arbitration_id)
        msg_name = mdef.name if mdef else f"Frame_0x{arbitration_id:03X}"

        if data_bytes is None:
            data_bytes = self.dbc.encode(arbitration_id, signals or {})
        data_bytes = bytes(data_bytes)[:dlc].ljust(dlc, b"\x00")

        if self._bus is not None and not is_error_frame and not self.is_bus_off and HAS_PYTHON_CAN and can is not None:
            try:
                frame = can.Message(
                    arbitration_id=arbitration_id,
                    data=data_bytes,
                    is_extended_id=arbitration_id > 0x7FF,
                )
                self._bus.send(frame, timeout=0.05)
            except Exception as exc:
                logger.debug("python-can transmit warning: %s", exc)

        decoded = {} if is_error_frame else self.dbc.decode(arbitration_id, data_bytes)
        data_hex = " ".join(f"{b:02X}" for b in data_bytes)
        now = datetime.now(timezone.utc).replace(tzinfo=None)

        record_dict = {
            "arbitration_id": arbitration_id,
            "arbitration_id_hex": f"0x{arbitration_id:03X}",
            "message_name": msg_name,
            "source_node": source_node,
            "direction": direction,
            "dlc": dlc,
            "data_hex": data_hex,
            "decoded_signals": decoded,
            "bus_mode": self.bus_mode,
            "is_error_frame": is_error_frame,
            "timestamp": now.isoformat(),
        }
        self._recent_frames.appendleft(record_dict)

        if persist:
            row = CANMessage(
                arbitration_id=arbitration_id,
                arbitration_id_hex=record_dict["arbitration_id_hex"],
                message_name=msg_name,
                source_node=source_node,
                direction=direction,
                dlc=dlc,
                data_hex=data_hex,
                decoded_signals=decoded,
                bus_mode=self.bus_mode,
                is_error_frame=is_error_frame,
                timestamp=now,
            )
            db.add(row)
            db.flush()
            record_dict["id"] = row.id

        return record_dict

    def emit_periodic_frames(
        self,
        db: Session,
        equipment_type: str,
        telemetry: Dict[str, Any],
        active_fault_types: List[str],
        source_key: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        emitted: List[Dict[str, Any]] = []
        self._alive_counter = (self._alive_counter + 1) % 256
        bus_key = source_key or equipment_type

        if "can_comm_failure" in active_fault_types:
            self.set_bus_off(True, bus_key)
            err = self.transmit(
                db,
                arbitration_id=0x100,
                data_bytes=b"\xFF\x00\x00\x00\x00\x00\x00\xEE",
                source_node="CAN_BUS",
                direction="RX",
                is_error_frame=True,
            )
            emitted.append(err)
            return emitted

        self.set_bus_off(False, bus_key)
        temp = float(telemetry["temperature"]) if telemetry.get("temperature") is not None else 175.0
        vib = float(telemetry.get("vibration") or 0.0)
        volt = float(telemetry.get("voltage") or 0.0)
        curr = float(telemetry.get("current") or 0.0)
        rpm = float(telemetry.get("rpm") or 0.0)
        press = float(telemetry.get("pressure") or 0.0)
        spd = float(telemetry.get("speed") or 0.0)
        soc = float(telemetry.get("battery_soc") or 0.0)

        fault_flags = 0
        if "high_temperature" in active_fault_types:
            fault_flags |= 0x01
        if "low_voltage" in active_fault_types:
            fault_flags |= 0x02
        if "sensor_disconnect" in active_fault_types:
            fault_flags |= 0x04
        if "excessive_vibration" in active_fault_types:
            fault_flags |= 0x08

        if equipment_type == "automotive_ecu":
            emitted.append(
                self.transmit(
                    db,
                    0x100,
                    signals={
                        "EngineRPM": rpm,
                        "CoolantTemp": temp,
                        "ThrottlePos": min(100.0, max(5.0, rpm / 55.0)),
                        "OilPressure": press,
                        "EngineLoad": min(100.0, max(10.0, curr * 1.4)),
                        "FaultFlags": float(fault_flags),
                    },
                    source_node="ECU",
                )
            )
            emitted.append(
                self.transmit(
                    db,
                    0x300,
                    signals={
                        "VehicleSpeed": spd,
                        "SystemVoltage": volt,
                        "VibrationLevel": vib,
                        "AmbientTemp": 26.0,
                        "DoorStatus": 0.0,
                        "WarningLamp": 1.0 if fault_flags else 0.0,
                        "AliveCounter": float(self._alive_counter),
                    },
                    source_node="BCM",
                )
            )
        elif equipment_type == "automotive_bms":
            emitted.append(
                self.transmit(
                    db,
                    0x200,
                    signals={
                        "BatteryVoltage": volt,
                        "BatteryCurrent": curr,
                        "BatterySOC": soc,
                        "PackTemp": temp,
                        "CellImbalance": 0.08 if "high_current" in active_fault_types else 0.02,
                        "BMSState": 3.0 if fault_flags else 1.0,
                    },
                    source_node="BMS",
                )
            )
        elif equipment_type in ("industrial_elevator", "industrial_motor"):
            # Mirror key drive metrics on gateway frames for unified CAN analyzer view
            emitted.append(
                self.transmit(
                    db,
                    0x300,
                    signals={
                        "VehicleSpeed": spd,
                        "SystemVoltage": min(25.5, volt / 16.0),
                        "VibrationLevel": vib,
                        "AmbientTemp": temp,
                        "DoorStatus": 0.0,
                        "WarningLamp": 1.0 if fault_flags else 0.0,
                        "AliveCounter": float(self._alive_counter),
                    },
                    source_node="GATEWAY",
                )
            )

        return emitted

    def get_recent(self, limit: int = 50) -> List[Dict[str, Any]]:
        return list(self._recent_frames)[:limit]

    def prune_history(self, db: Session) -> None:
        max_rows = self.settings.CAN_HISTORY_MAX_ROWS
        count = db.query(CANMessage).count()
        if count > max_rows:
            excess = count - max_rows
            old_ids = [
                r[0]
                for r in db.query(CANMessage.id)
                .order_by(CANMessage.timestamp.asc())
                .limit(excess)
                .all()
            ]
            if old_ids:
                db.query(CANMessage).filter(CANMessage.id.in_(old_ids)).delete(synchronize_session=False)


can_simulator = VirtualCANSimulator()
