from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.can.simulator import can_simulator
from app.core.database import get_db
from app.models.entities import CANMessage, User
from app.schemas.api_schemas import CANMessageOut, CANSendRequest

router = APIRouter(prefix="/can", tags=["CAN Bus Simulator"])


@router.get("/status")
def can_status():
    return can_simulator.status_info()


@router.get("/messages", response_model=List[CANMessageOut])
def list_can_messages(
    limit: int = Query(default=60, ge=1, le=300),
    arbitration_id_hex: Optional[str] = Query(default=None),
    source_node: Optional[str] = Query(default=None),
    errors_only: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    q = db.query(CANMessage)
    if arbitration_id_hex:
        q = q.filter(CANMessage.arbitration_id_hex == arbitration_id_hex.upper())
    if source_node:
        q = q.filter(CANMessage.source_node == source_node.upper())
    if errors_only:
        q = q.filter(CANMessage.is_error_frame == True)  # noqa: E712
    return q.order_by(CANMessage.timestamp.desc()).limit(limit).all()


@router.get("/history", response_model=List[CANMessageOut])
def can_history(
    limit: int = Query(default=150, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return (
        db.query(CANMessage)
        .order_by(CANMessage.timestamp.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


@router.post("/send")
def send_can_frame(
    payload: CANSendRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "engineer")),
):
    data_bytes = None
    if payload.data_hex:
        cleaned = payload.data_hex.replace(" ", "").replace("0x", "").replace("0X", "")
        if len(cleaned) % 2 != 0:
            raise HTTPException(status_code=400, detail="Hex payload must contain an even number of characters")
        try:
            data_bytes = bytes.fromhex(cleaned)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid hex payload format")
        if len(data_bytes) > payload.dlc:
            raise HTTPException(
                status_code=400,
                detail=f"Hex payload length ({len(data_bytes)} bytes) exceeds DLC ({payload.dlc} bytes)",
            )

    frame = can_simulator.transmit(
        db,
        arbitration_id=payload.arbitration_id,
        signals=payload.signals,
        data_bytes=data_bytes,
        source_node=payload.source_node.upper(),
        direction="TX",
        dlc=payload.dlc,
        persist=True,
    )
    db.commit()
    return frame
