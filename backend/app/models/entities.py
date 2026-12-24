from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


# 1. users
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), default="engineer", nullable=False)  # admin | engineer | viewer
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


# 2. equipment
class Equipment(Base):
    __tablename__ = "equipment"

    id = Column(Integer, primary_key=True, index=True)
    equipment_code = Column(String(64), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    equipment_type = Column(String(64), nullable=False, index=True)
    # industrial_elevator | industrial_motor | automotive_ecu | automotive_bms
    category = Column(String(64), nullable=False, index=True)  # industrial | automotive
    description = Column(Text, default="", nullable=False)
    status = Column(String(32), default="online", nullable=False)  # online | warning | critical | offline
    health_score = Column(Float, default=100.0, nullable=False)
    operating_hours = Column(Float, default=0.0, nullable=False)
    current_parameters = Column(JSON, default=dict, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    configuration = relationship("EquipmentConfiguration", back_populates="equipment", uselist=False, cascade="all, delete-orphan")
    simulations = relationship("Simulation", back_populates="equipment", cascade="all, delete-orphan")
    telemetry = relationship("SensorTelemetry", back_populates="equipment", cascade="all, delete-orphan")
    ecus = relationship("ECUModule", back_populates="equipment", cascade="all, delete-orphan")
    dtcs = relationship("DiagnosticTroubleCode", back_populates="equipment", cascade="all, delete-orphan")
    anomalies = relationship("AnomalyEvent", back_populates="equipment", cascade="all, delete-orphan")
    maintenance_records = relationship("MaintenanceRecord", back_populates="equipment", cascade="all, delete-orphan")
    fault_injections = relationship("FaultInjection", back_populates="equipment", cascade="all, delete-orphan")


# 3. equipment_configurations
class EquipmentConfiguration(Base):
    __tablename__ = "equipment_configurations"

    id = Column(Integer, primary_key=True, index=True)
    equipment_id = Column(Integer, ForeignKey("equipment.id", ondelete="CASCADE"), unique=True, nullable=False)
    sampling_interval_sec = Column(Float, default=1.0, nullable=False)
    simulation_speed = Column(Float, default=1.0, nullable=False)
    operating_mode = Column(String(32), default="normal", nullable=False)  # normal | warning | fault
    nominal_values = Column(JSON, default=dict, nullable=False)
    sensor_limits = Column(JSON, default=dict, nullable=False)
    noise_config = Column(JSON, default=dict, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    equipment = relationship("Equipment", back_populates="configuration")


# 4. simulations
class Simulation(Base):
    __tablename__ = "simulations"

    id = Column(Integer, primary_key=True, index=True)
    equipment_id = Column(Integer, ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True)
    state = Column(String(32), default="stopped", nullable=False)  # running | paused | stopped
    mode = Column(String(32), default="normal", nullable=False)  # normal | warning | fault
    speed = Column(Float, default=1.0, nullable=False)
    active_scenario = Column(String(128), nullable=True)
    ticks_executed = Column(Integer, default=0, nullable=False)
    started_at = Column(DateTime, nullable=True)
    stopped_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    equipment = relationship("Equipment", back_populates="simulations")


# 5. sensor_telemetry
class SensorTelemetry(Base):
    __tablename__ = "sensor_telemetry"

    id = Column(Integer, primary_key=True, index=True)
    equipment_id = Column(Integer, ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True)
    timestamp = Column(DateTime, default=utcnow, nullable=False, index=True)
    temperature = Column(Float, nullable=True)
    vibration = Column(Float, nullable=True)
    voltage = Column(Float, nullable=True)
    current = Column(Float, nullable=True)
    rpm = Column(Float, nullable=True)
    pressure = Column(Float, nullable=True)
    speed = Column(Float, nullable=True)
    battery_soc = Column(Float, nullable=True)
    health_score = Column(Float, default=100.0, nullable=False)
    operating_mode = Column(String(32), default="normal", nullable=False)
    sensor_status = Column(String(32), default="ok", nullable=False)  # ok | degraded | disconnected | fault
    is_anomaly = Column(Boolean, default=False, nullable=False)

    equipment = relationship("Equipment", back_populates="telemetry")

    __table_args__ = (
        Index("ix_telemetry_equipment_ts", "equipment_id", "timestamp"),
    )


# 6. ecu_modules
class ECUModule(Base):
    __tablename__ = "ecu_modules"

    id = Column(Integer, primary_key=True, index=True)
    ecu_code = Column(String(64), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    ecu_type = Column(String(32), nullable=False)  # ECU | BMS | BCM
    equipment_id = Column(Integer, ForeignKey("equipment.id", ondelete="SET NULL"), nullable=True, index=True)
    status = Column(String(32), default="active", nullable=False)  # active | degraded | timeout | offline
    comm_status = Column(String(32), default="online", nullable=False)  # online | intermittent | bus_off | timeout
    diag_status = Column(String(32), default="healthy", nullable=False)  # healthy | warning | fault
    firmware_version = Column(String(32), default="1.4.2-sim", nullable=False)
    can_tx_id = Column(String(16), nullable=False)
    last_heartbeat = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    equipment = relationship("Equipment", back_populates="ecus")
    signals = relationship("ECUSignal", back_populates="ecu", cascade="all, delete-orphan")
    dtcs = relationship("DiagnosticTroubleCode", back_populates="ecu", cascade="all, delete-orphan")


# 7. ecu_signals
class ECUSignal(Base):
    __tablename__ = "ecu_signals"

    id = Column(Integer, primary_key=True, index=True)
    ecu_id = Column(Integer, ForeignKey("ecu_modules.id", ondelete="CASCADE"), nullable=False, index=True)
    signal_name = Column(String(128), nullable=False)
    value = Column(Float, nullable=False)
    unit = Column(String(32), default="", nullable=False)
    min_value = Column(Float, nullable=True)
    max_value = Column(Float, nullable=True)
    status = Column(String(32), default="valid", nullable=False)  # valid | out_of_range | timeout | fault
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    ecu = relationship("ECUModule", back_populates="signals")

    __table_args__ = (
        Index("ix_ecu_signal_unique_pair", "ecu_id", "signal_name"),
    )


# 8. can_messages
class CANMessage(Base):
    __tablename__ = "can_messages"

    id = Column(Integer, primary_key=True, index=True)
    arbitration_id = Column(Integer, nullable=False, index=True)
    arbitration_id_hex = Column(String(16), nullable=False, index=True)
    message_name = Column(String(128), default="UnknownFrame", nullable=False)
    source_node = Column(String(64), default="SIM", nullable=False)
    direction = Column(String(8), default="TX", nullable=False)  # TX | RX
    dlc = Column(Integer, default=8, nullable=False)
    data_hex = Column(String(64), nullable=False)
    decoded_signals = Column(JSON, default=dict, nullable=False)
    bus_mode = Column(String(32), default="virtual_internal", nullable=False)
    is_error_frame = Column(Boolean, default=False, nullable=False)
    timestamp = Column(DateTime, default=utcnow, nullable=False, index=True)


# 9. diagnostic_trouble_codes
class DiagnosticTroubleCode(Base):
    __tablename__ = "diagnostic_trouble_codes"

    id = Column(Integer, primary_key=True, index=True)
    dtc_code = Column(String(32), nullable=False, index=True)
    description = Column(String(255), nullable=False)
    severity = Column(String(32), default="warning", nullable=False)  # info | warning | critical
    status = Column(String(32), default="active", nullable=False, index=True)  # active | pending | cleared
    equipment_id = Column(Integer, ForeignKey("equipment.id", ondelete="CASCADE"), nullable=True, index=True)
    ecu_id = Column(Integer, ForeignKey("ecu_modules.id", ondelete="SET NULL"), nullable=True, index=True)
    source = Column(String(64), default="diagnostics_engine", nullable=False)
    details = Column(JSON, default=dict, nullable=False)
    detected_at = Column(DateTime, default=utcnow, nullable=False, index=True)
    cleared_at = Column(DateTime, nullable=True)

    equipment = relationship("Equipment", back_populates="dtcs")
    ecu = relationship("ECUModule", back_populates="dtcs")


# 10. anomaly_events
class AnomalyEvent(Base):
    __tablename__ = "anomaly_events"

    id = Column(Integer, primary_key=True, index=True)
    equipment_id = Column(Integer, ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True)
    is_anomaly = Column(Boolean, default=True, nullable=False)
    predicted_fault_category = Column(String(128), nullable=False, index=True)
    anomaly_score = Column(Float, nullable=False)
    confidence = Column(Float, nullable=True)
    severity = Column(String(32), default="warning", nullable=False)  # low | warning | critical
    model_used = Column(String(128), nullable=False)
    explanation = Column(Text, nullable=False)
    abnormal_parameters = Column(JSON, default=list, nullable=False)
    sensor_snapshot = Column(JSON, default=dict, nullable=False)
    detected_at = Column(DateTime, default=utcnow, nullable=False, index=True)

    equipment = relationship("Equipment", back_populates="anomalies")


# 11. maintenance_records
class MaintenanceRecord(Base):
    __tablename__ = "maintenance_records"

    id = Column(Integer, primary_key=True, index=True)
    equipment_id = Column(Integer, ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True)
    health_score = Column(Float, nullable=False)
    status = Column(String(32), nullable=False)  # healthy | warning | critical
    priority = Column(String(32), nullable=False)  # low | medium | high | urgent
    risk_level = Column(String(32), nullable=False)  # low | moderate | high | severe
    predicted_window = Column(String(128), nullable=False)
    recommendation = Column(Text, nullable=False)
    contributing_factors = Column(JSON, default=list, nullable=False)
    resolved = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False, index=True)

    equipment = relationship("Equipment", back_populates="maintenance_records")


# 12. test_suites
class TestSuite(Base):
    __tablename__ = "test_suites"

    id = Column(Integer, primary_key=True, index=True)
    suite_code = Column(String(64), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text, default="", nullable=False)
    category = Column(String(64), default="ecu_validation", nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    test_cases = relationship("TestCase", back_populates="suite", cascade="all, delete-orphan")


# 13. test_cases
class TestCase(Base):
    __tablename__ = "test_cases"

    id = Column(Integer, primary_key=True, index=True)
    test_code = Column(String(64), unique=True, index=True, nullable=False)
    suite_id = Column(Integer, ForeignKey("test_suites.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    category = Column(String(64), nullable=False, index=True)
    description = Column(Text, default="", nullable=False)
    preconditions = Column(Text, default="", nullable=False)
    input_conditions = Column(JSON, default=dict, nullable=False)
    expected_result = Column(Text, nullable=False)
    target_ecu_type = Column(String(32), default="ALL", nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    suite = relationship("TestSuite", back_populates="test_cases")
    executions = relationship("TestExecution", back_populates="test_case", cascade="all, delete-orphan")


# 14. test_executions
class TestExecution(Base):
    __tablename__ = "test_executions"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String(64), index=True, nullable=False)
    test_case_id = Column(Integer, ForeignKey("test_cases.id", ondelete="CASCADE"), nullable=False, index=True)
    ecu_id = Column(Integer, ForeignKey("ecu_modules.id", ondelete="SET NULL"), nullable=True, index=True)
    status = Column(String(16), nullable=False, index=True)  # PASS | FAIL | ERROR
    expected_value = Column(Text, nullable=False)
    actual_value = Column(Text, nullable=False)
    error_details = Column(Text, nullable=True)
    duration_ms = Column(Float, default=0.0, nullable=False)
    executed_by = Column(String(255), default="system", nullable=False)
    executed_at = Column(DateTime, default=utcnow, nullable=False, index=True)

    test_case = relationship("TestCase", back_populates="executions")


# 15. fault_injections
class FaultInjection(Base):
    __tablename__ = "fault_injections"

    id = Column(Integer, primary_key=True, index=True)
    equipment_id = Column(Integer, ForeignKey("equipment.id", ondelete="CASCADE"), nullable=False, index=True)
    fault_type = Column(String(64), nullable=False, index=True)
    severity = Column(Float, default=0.8, nullable=False)
    active = Column(Boolean, default=True, nullable=False, index=True)
    parameters = Column(JSON, default=dict, nullable=False)
    injected_by = Column(String(255), default="system", nullable=False)
    injected_at = Column(DateTime, default=utcnow, nullable=False, index=True)
    cleared_at = Column(DateTime, nullable=True)

    equipment = relationship("Equipment", back_populates="fault_injections")


# 16. system_alerts
class SystemAlert(Base):
    __tablename__ = "system_alerts"

    id = Column(Integer, primary_key=True, index=True)
    equipment_id = Column(Integer, ForeignKey("equipment.id", ondelete="SET NULL"), nullable=True, index=True)
    alert_type = Column(String(64), nullable=False)
    severity = Column(String(32), nullable=False, index=True)  # info | warning | critical
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    acknowledged = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=utcnow, nullable=False, index=True)
    acknowledged_at = Column(DateTime, nullable=True)


# 17. audit_logs
class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    user_email = Column(String(255), default="system", nullable=False)
    action = Column(String(128), nullable=False, index=True)
    entity_type = Column(String(64), nullable=False)
    entity_id = Column(String(64), nullable=True)
    details = Column(JSON, default=dict, nullable=False)
    ip_address = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False, index=True)
