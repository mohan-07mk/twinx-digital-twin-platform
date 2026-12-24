from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


# --- Auth ---
class UserRegister(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)
    role: str = Field(default="engineer", pattern="^(engineer|viewer)$")


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Equipment ---
class EquipmentCreate(BaseModel):
    equipment_code: str = Field(min_length=2, max_length=64)
    name: str = Field(min_length=2, max_length=255)
    equipment_type: str = Field(
        pattern="^(industrial_elevator|industrial_motor|automotive_ecu|automotive_bms)$"
    )
    description: str = ""
    sampling_interval_sec: float = Field(default=1.0, ge=0.2, le=10.0)


class EquipmentUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    description: Optional[str] = None
    status: Optional[str] = Field(default=None, pattern="^(online|warning|critical|offline)$")
    sampling_interval_sec: Optional[float] = Field(default=None, ge=0.2, le=10.0)


class EquipmentConfigOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    sampling_interval_sec: float
    simulation_speed: float
    operating_mode: str
    nominal_values: Dict[str, Any]
    sensor_limits: Dict[str, Any]
    noise_config: Dict[str, Any]


class EquipmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    equipment_code: str
    name: str
    equipment_type: str
    category: str
    description: str
    status: str
    health_score: float
    operating_hours: float
    current_parameters: Dict[str, Any]
    created_at: datetime
    updated_at: datetime
    configuration: Optional[EquipmentConfigOut] = None


# --- Simulation ---
class SimulationControlRequest(BaseModel):
    equipment_id: Optional[int] = None
    speed: Optional[float] = Field(default=None, ge=0.25, le=10.0)
    mode: Optional[str] = Field(default=None, pattern="^(normal|warning|fault)$")


class ScenarioTriggerRequest(BaseModel):
    scenario_id: str


class SimulationStatusOut(BaseModel):
    equipment_id: int
    equipment_code: str
    equipment_name: str
    state: str
    mode: str
    speed: float
    active_scenario: Optional[str] = None
    ticks_executed: int
    health_score: float
    status: str
    updated_at: datetime


# --- Telemetry ---
class TelemetryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    equipment_id: int
    timestamp: datetime
    temperature: Optional[float]
    vibration: Optional[float]
    voltage: Optional[float]
    current: Optional[float]
    rpm: Optional[float]
    pressure: Optional[float]
    speed: Optional[float]
    battery_soc: Optional[float]
    health_score: float
    operating_mode: str
    sensor_status: str
    is_anomaly: bool


# --- ECU & DTC ---
class ECUSignalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ecu_id: int
    signal_name: str
    value: float
    unit: str
    min_value: Optional[float]
    max_value: Optional[float]
    status: str
    updated_at: datetime


class ECUOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ecu_code: str
    name: str
    ecu_type: str
    equipment_id: Optional[int]
    status: str
    comm_status: str
    diag_status: str
    firmware_version: str
    can_tx_id: str
    last_heartbeat: datetime
    active_dtc_count: int = 0


class DTCOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    dtc_code: str
    description: str
    severity: str
    status: str
    equipment_id: Optional[int]
    ecu_id: Optional[int]
    source: str
    details: Dict[str, Any]
    detected_at: datetime
    cleared_at: Optional[datetime]


class UDSRequest(BaseModel):
    service_id: str = Field(description="Simulated UDS-style SID: 0x10, 0x19, 0x14, 0x22, 0x3E")
    sub_function: Optional[str] = None
    did: Optional[str] = None


# --- CAN ---
class CANSendRequest(BaseModel):
    arbitration_id: int = Field(ge=0, le=0x1FFFFFFF)
    data_hex: Optional[str] = None
    signals: Optional[Dict[str, float]] = None
    source_node: str = "TESTER"
    dlc: int = Field(default=8, ge=1, le=8)


class CANMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    arbitration_id: int
    arbitration_id_hex: str
    message_name: str
    source_node: str
    direction: str
    dlc: int
    data_hex: str
    decoded_signals: Dict[str, Any]
    bus_mode: str
    is_error_frame: bool
    timestamp: datetime


# --- AI / ML ---
class AIDetectRequest(BaseModel):
    equipment_id: int
    temperature: Optional[float] = None
    vibration: Optional[float] = None
    voltage: Optional[float] = None
    current: Optional[float] = None
    rpm: Optional[float] = None
    pressure: Optional[float] = None
    speed: Optional[float] = None
    battery_soc: Optional[float] = None
    sensor_status: str = "ok"


class AnomalyEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    equipment_id: int
    is_anomaly: bool
    predicted_fault_category: str
    anomaly_score: float
    confidence: Optional[float]
    severity: str
    model_used: str
    explanation: str
    abnormal_parameters: List[str]
    sensor_snapshot: Dict[str, Any]
    detected_at: datetime


# --- Maintenance ---
class MaintenanceRecommendRequest(BaseModel):
    equipment_id: int


class MaintenanceRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    equipment_id: int
    health_score: float
    status: str
    priority: str
    risk_level: str
    predicted_window: str
    recommendation: str
    contributing_factors: List[str]
    resolved: bool
    created_at: datetime


# --- Testing ---
class TestCaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    test_code: str
    suite_id: int
    name: str
    category: str
    description: str
    preconditions: str
    input_conditions: Dict[str, Any]
    expected_result: str
    target_ecu_type: str


class TestSuiteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    suite_code: str
    name: str
    description: str
    category: str
    test_cases: List[TestCaseOut] = []


class TestSuiteCreate(BaseModel):
    suite_code: str = Field(min_length=2, max_length=64)
    name: str = Field(min_length=2, max_length=255)
    description: str = ""
    category: str = "ecu_validation"


class TestExecuteRequest(BaseModel):
    ecu_id: Optional[int] = None
    suite_id: Optional[int] = None
    test_case_ids: Optional[List[int]] = None


class TestExecutionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    run_id: str
    test_case_id: int
    test_code: Optional[str] = None
    test_name: Optional[str] = None
    category: Optional[str] = None
    ecu_id: Optional[int]
    status: str
    expected_value: str
    actual_value: str
    error_details: Optional[str]
    duration_ms: float
    executed_by: str
    executed_at: datetime


# --- Fault Injection ---
class FaultInjectRequest(BaseModel):
    equipment_id: int
    fault_type: str = Field(
        pattern="^(high_temperature|excessive_vibration|low_voltage|high_current|abnormal_rpm|sensor_disconnect|can_comm_failure|ecu_timeout|performance_degradation)$"
    )
    severity: float = Field(default=0.85, ge=0.1, le=1.0)
    parameters: Dict[str, Any] = Field(default_factory=dict)


class FaultResetRequest(BaseModel):
    equipment_id: Optional[int] = None


class FaultInjectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    equipment_id: int
    fault_type: str
    severity: float
    active: bool
    parameters: Dict[str, Any]
    injected_by: str
    injected_at: datetime
    cleared_at: Optional[datetime]


# --- Alerts & Audit ---
class SystemAlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    equipment_id: Optional[int]
    alert_type: str
    severity: str
    title: str
    message: str
    acknowledged: bool
    created_at: datetime
    acknowledged_at: Optional[datetime]


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_email: str
    action: str
    entity_type: str
    entity_id: Optional[str]
    details: Dict[str, Any]
    created_at: datetime
