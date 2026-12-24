"""DBC parser and encoder/decoder.

Uses `cantools` when installed; falls back cleanly to a pure-Python parser
supporting standard little-endian (Intel @1) DBC definitions used in twinx_vehicle.dbc.
"""

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Any, Dict, List, Optional

from app.core.logging import logger

try:
    import cantools  # type: ignore
    HAS_CANTOOLS = True
except ImportError:
    cantools = None
    HAS_CANTOOLS = False


@dataclass
class DBCSignalDef:
    name: str
    start_bit: int
    length: int
    byte_order: str  # "little_endian" | "big_endian"
    is_signed: bool
    scale: float
    offset: float
    minimum: float
    maximum: float
    unit: str


@dataclass
class DBCMessageDef:
    frame_id: int
    name: str
    length: int
    senders: List[str] = field(default_factory=list)
    signals: List[DBCSignalDef] = field(default_factory=list)


_BO_RE = re.compile(r"^BO_\s+(\d+)\s+(\w+)\s*:\s*(\d+)\s+(\w+)")
_SG_RE = re.compile(
    r"^\s*SG_\s+(\w+)\s*:\s*(\d+)\|(\d+)@([01])([+-])\s*"
    r"\(([^,]+),([^)]+)\)\s*\[([^|]+)\|([^\]]+)\]\s*\"([^\"]*)\""
)


class DBCDatabase:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.backend = "pure_python_fallback"
        self._ct_db = None
        self._messages_by_id: Dict[int, DBCMessageDef] = {}
        self._messages_by_name: Dict[str, DBCMessageDef] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            logger.warning("DBC file not found at %s", self.path)
            return

        if HAS_CANTOOLS and cantools is not None:
            try:
                self._ct_db = cantools.database.load_file(str(self.path))
                self.backend = "cantools"
                for msg in self._ct_db.messages:
                    mdef = DBCMessageDef(
                        frame_id=msg.frame_id,
                        name=msg.name,
                        length=msg.length,
                        senders=list(msg.senders),
                        signals=[
                            DBCSignalDef(
                                name=s.name,
                                start_bit=s.start,
                                length=s.length,
                                byte_order=s.byte_order,
                                is_signed=s.is_signed,
                                scale=float(s.scale),
                                offset=float(s.offset),
                                minimum=float(s.minimum) if s.minimum is not None else 0.0,
                                maximum=float(s.maximum) if s.maximum is not None else 0.0,
                                unit=s.unit or "",
                            )
                            for s in msg.signals
                        ],
                    )
                    self._messages_by_id[mdef.frame_id] = mdef
                    self._messages_by_name[mdef.name] = mdef
                logger.info("Loaded DBC via cantools: %d messages", len(self._messages_by_id))
                return
            except Exception as exc:
                logger.warning("cantools failed to load DBC (%s); falling back to pure Python", exc)

        current: Optional[DBCMessageDef] = None
        with open(self.path, "r", encoding="utf-8") as f:
            for line in f:
                bo_match = _BO_RE.match(line.strip())
                if bo_match:
                    frame_id = int(bo_match.group(1))
                    name = bo_match.group(2)
                    length = int(bo_match.group(3))
                    sender = bo_match.group(4)
                    current = DBCMessageDef(
                        frame_id=frame_id, name=name, length=length, senders=[sender]
                    )
                    self._messages_by_id[frame_id] = current
                    self._messages_by_name[name] = current
                    continue
                sg_match = _SG_RE.match(line)
                if sg_match and current is not None:
                    sig = DBCSignalDef(
                        name=sg_match.group(1),
                        start_bit=int(sg_match.group(2)),
                        length=int(sg_match.group(3)),
                        byte_order="little_endian" if sg_match.group(4) == "1" else "big_endian",
                        is_signed=sg_match.group(5) == "-",
                        scale=float(sg_match.group(6)),
                        offset=float(sg_match.group(7)),
                        minimum=float(sg_match.group(8)),
                        maximum=float(sg_match.group(9)),
                        unit=sg_match.group(10),
                    )
                    current.signals.append(sig)
        logger.info("Loaded DBC via pure-Python parser: %d messages", len(self._messages_by_id))

    @property
    def messages(self) -> List[DBCMessageDef]:
        return list(self._messages_by_id.values())

    def get_message_by_id(self, frame_id: int) -> Optional[DBCMessageDef]:
        return self._messages_by_id.get(frame_id)

    def encode(self, frame_id: int, signals: Dict[str, float]) -> bytes:
        mdef = self._messages_by_id.get(frame_id)
        if not mdef:
            return bytes(8)

        if self._ct_db is not None:
            try:
                ct_msg = self._ct_db.get_message_by_frame_id(frame_id)
                safe_vals = {}
                for s in ct_msg.signals:
                    v = float(signals.get(s.name, s.offset if s.offset is not None else 0.0))
                    if s.minimum is not None:
                        v = max(float(s.minimum), v)
                    if s.maximum is not None:
                        v = min(float(s.maximum), v)
                    safe_vals[s.name] = v
                return ct_msg.encode(safe_vals)
            except Exception as exc:
                logger.debug("cantools encode fallback for 0x%X: %s", frame_id, exc)

        raw_int = 0
        for s in mdef.signals:
            phys = float(signals.get(s.name, s.offset))
            phys = max(s.minimum, min(s.maximum, phys)) if s.maximum > s.minimum else phys
            scaled = int(round((phys - s.offset) / (s.scale or 1.0)))
            mask = (1 << s.length) - 1
            if s.is_signed:
                min_raw = -(1 << (s.length - 1))
                max_raw = (1 << (s.length - 1)) - 1
                scaled = max(min_raw, min(max_raw, scaled))
                if scaled < 0:
                    scaled = scaled & mask
            else:
                scaled = max(0, min(mask, scaled))
            raw_int |= (scaled & mask) << s.start_bit
        return raw_int.to_bytes(mdef.length, byteorder="little", signed=False)

    def decode(self, frame_id: int, data: bytes) -> Dict[str, Any]:
        mdef = self._messages_by_id.get(frame_id)
        if not mdef:
            return {}

        padded = bytes(data).ljust(mdef.length, b"\x00")[: mdef.length]
        if self._ct_db is not None:
            try:
                ct_msg = self._ct_db.get_message_by_frame_id(frame_id)
                decoded = ct_msg.decode(padded, decode_choices=False)
                return {k: round(float(v), 3) if isinstance(v, (int, float)) else v for k, v in decoded.items()}
            except Exception as exc:
                logger.debug("cantools decode fallback for 0x%X: %s", frame_id, exc)

        raw_int = int.from_bytes(padded, byteorder="little", signed=False)
        out: Dict[str, Any] = {}
        for s in mdef.signals:
            mask = (1 << s.length) - 1
            val = (raw_int >> s.start_bit) & mask
            if s.is_signed and (val & (1 << (s.length - 1))):
                val -= 1 << s.length
            phys = val * s.scale + s.offset
            out[s.name] = round(phys, 3)
        return out
