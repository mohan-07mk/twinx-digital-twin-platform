"""Idempotent seed data loader for TWINX platform."""

from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import logger
from app.core.security import hash_password
from app.maintenance.engine import generate_maintenance_recommendation
from app.models.entities import (
    ECUModule,
    Equipment,
    EquipmentConfiguration,
    SensorTelemetry,
    Simulation,
    TestCase,
    TestSuite,
    User,
)
from app.simulation.profiles import get_profile
from app.simulation.sensor_simulator import SensorSimulator


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def seed_database(db: Session) -> None:
    settings = get_settings()

    # 1. Seed users only when explicit credentials are configured via environment
    if settings.SEED_DEMO_DATA:
        if settings.DEFAULT_ADMIN_PASSWORD:
            if not db.query(User).filter(User.email == settings.DEFAULT_ADMIN_EMAIL).first():
                db.add(
                    User(
                        email=settings.DEFAULT_ADMIN_EMAIL,
                        full_name="TWINX System Admin",
                        hashed_password=hash_password(settings.DEFAULT_ADMIN_PASSWORD),
                        role="admin",
                    )
                )
        else:
            logger.warning(
                "DEFAULT_ADMIN_PASSWORD not set; skipping admin account seed (set via .env to seed)."
            )
        if settings.DEFAULT_ENGINEER_PASSWORD:
            if not db.query(User).filter(User.email == settings.DEFAULT_ENGINEER_EMAIL).first():
                db.add(
                    User(
                        email=settings.DEFAULT_ENGINEER_EMAIL,
                        full_name="Lead Diagnostics Engineer",
                        hashed_password=hash_password(settings.DEFAULT_ENGINEER_PASSWORD),
                        role="engineer",
                    )
                )
        else:
            logger.warning(
                "DEFAULT_ENGINEER_PASSWORD not set; skipping engineer account seed (set via .env to seed)."
            )
        db.commit()

    # 2. Seed 4 primary Digital Twin equipment units
    default_equipment = [
        {
            "equipment_code": "ELV-001",
            "name": "Tower A Traction Elevator #1",
            "equipment_type": "industrial_elevator",
            "category": "industrial",
            "description": "High-rise traction elevator digital twin for thermal, drive current, and cabin speed monitoring.",
            "operating_hours": 1840.5,
        },
        {
            "equipment_code": "MTR-001",
            "name": "Pump Drive Induction Motor #4",
            "equipment_type": "industrial_motor",
            "category": "industrial",
            "description": "75 kW 3-phase induction motor monitored for bearing vibration, current load, and winding temperature.",
            "operating_hours": 2610.0,
        },
        {
            "equipment_code": "ECU-ENG-001",
            "name": "Vehicle Powertrain Engine ECU",
            "equipment_type": "automotive_ecu",
            "category": "automotive",
            "description": "Simulated ICE powertrain control unit generating coolant, oil pressure, RPM, and 12V telemetry over CAN.",
            "operating_hours": 642.2,
        },
        {
            "equipment_code": "BMS-EV-001",
            "name": "EV 400V Traction Battery Pack",
            "equipment_type": "automotive_bms",
            "category": "automotive",
            "description": "High-voltage EV battery management digital twin tracking pack voltage, current, SOC, and cell temperature.",
            "operating_hours": 412.8,
        },
    ]

    eq_map = {}
    for item in default_equipment:
        eq = db.query(Equipment).filter(Equipment.equipment_code == item["equipment_code"]).first()
        if not eq:
            profile = get_profile(item["equipment_type"])
            eq = Equipment(
                equipment_code=item["equipment_code"],
                name=item["name"],
                equipment_type=item["equipment_type"],
                category=item["category"],
                description=item["description"],
                status="online",
                health_score=96.5,
                operating_hours=item["operating_hours"],
                current_parameters={**profile["nominal"], "sensor_status": "ok", "active_faults": []},
            )
            db.add(eq)
            db.flush()

            db.add(
                EquipmentConfiguration(
                    equipment_id=eq.id,
                    sampling_interval_sec=profile["sampling_interval_sec"],
                    simulation_speed=1.0,
                    operating_mode="normal",
                    nominal_values=profile["nominal"],
                    sensor_limits=profile["limits"],
                    noise_config=profile["noise"],
                )
            )
            db.add(
                Simulation(
                    equipment_id=eq.id,
                    state="running",
                    mode="normal",
                    speed=1.0,
                    ticks_executed=0,
                    started_at=utcnow(),
                )
            )

            # Warm up 25 historical telemetry rows so charts render real series immediately
            sim = SensorSimulator(seed=2026 + eq.id)
            now = utcnow()
            for idx in range(25):
                ts = now - timedelta(seconds=(25 - idx) * 2)
                vals = sim.generate(eq.id, eq.equipment_type, profile, mode="normal", tick=idx)
                db.add(
                    SensorTelemetry(
                        equipment_id=eq.id,
                        timestamp=ts,
                        temperature=vals["temperature"],
                        vibration=vals["vibration"],
                        voltage=vals["voltage"],
                        current=vals["current"],
                        rpm=vals["rpm"],
                        pressure=vals["pressure"],
                        speed=vals["speed"],
                        battery_soc=vals["battery_soc"],
                        health_score=round(95.0 + (idx % 4) * 0.8, 1),
                        operating_mode="normal",
                        sensor_status=vals["sensor_status"],
                        is_anomaly=False,
                    )
                )
            db.commit()
            generate_maintenance_recommendation(db, eq, persist=True)
        eq_map[item["equipment_code"]] = eq

    # 3. Seed 3 Virtual ECU Modules (ECU, BMS, BCM)
    ecu_defs = [
        {
            "ecu_code": "ECU-PT-01",
            "name": "Engine Control Unit (Powertrain)",
            "ecu_type": "ECU",
            "equipment_code": "ECU-ENG-001",
            "can_tx_id": "0x100",
            "firmware_version": "2.4.1-sim",
        },
        {
            "ecu_code": "BMS-HV-01",
            "name": "Battery Management System (HV Pack)",
            "ecu_type": "BMS",
            "equipment_code": "BMS-EV-001",
            "can_tx_id": "0x200",
            "firmware_version": "3.1.0-sim",
        },
        {
            "ecu_code": "BCM-CH-01",
            "name": "Vehicle Body Control Module",
            "ecu_type": "BCM",
            "equipment_code": "ECU-ENG-001",
            "can_tx_id": "0x300",
            "firmware_version": "1.9.4-sim",
        },
    ]
    for ed in ecu_defs:
        if not db.query(ECUModule).filter(ECUModule.ecu_code == ed["ecu_code"]).first():
            eq = eq_map.get(ed["equipment_code"])
            db.add(
                ECUModule(
                    ecu_code=ed["ecu_code"],
                    name=ed["name"],
                    ecu_type=ed["ecu_type"],
                    equipment_id=eq.id if eq else None,
                    status="active",
                    comm_status="online",
                    diag_status="healthy",
                    firmware_version=ed["firmware_version"],
                    can_tx_id=ed["can_tx_id"],
                    last_heartbeat=utcnow(),
                )
            )
    db.commit()

    # 4. Seed Automated Test Suites & 10 Core Test Cases
    suite_code = "SUITE-ECU-CORE"
    suite = db.query(TestSuite).filter(TestSuite.suite_code == suite_code).first()
    if not suite:
        suite = TestSuite(
            suite_code=suite_code,
            name="Core Automotive ECU & Diagnostics Validation Suite",
            description="Automated software-in-the-loop regression suite covering startup, CAN DBC round-trip, sensor bounds, fault injection, UDS-style diagnostics, thresholds, timeouts, and recovery.",
            category="ecu_validation",
        )
        db.add(suite)
        db.flush()

        cases = [
            ("TC-001", "ECU Startup & TesterPresent Heartbeat", "ecu_startup", "Verify ECU responds positively (0x7E) to UDS-style 0x3E TesterPresent after boot.", "ECU initialized and online", {"service_id": "0x3E"}, "Positive response 0x7E"),
            ("TC-002", "CAN DBC Frame Encode/Decode Integrity", "can_communication", "Encode EngineStatus (0x100) signals via DBC and validate round-trip decode accuracy.", "Virtual CAN simulator active", {"frame_id": "0x100"}, "Decode error < 1.0 RPM and < 1.5 degC"),
            ("TC-003", "Sensor Telemetry Completeness Validation", "sensor_validation", "Confirm all 8 virtual sensor channels emit valid non-null readings in normal mode.", "Equipment in normal operating mode", {"mode": "normal"}, "8/8 valid sensor readings"),
            ("TC-004", "Nominal Signal Range Verification", "signal_range", "Check generated telemetry values fall strictly within equipment operating limits.", "Equipment configured with valid profile", {"mode": "normal"}, "0 out-of-range violations"),
            ("TC-005", "Sensor Disconnection Fault Injection", "fault_injection", "Inject open-circuit sensor disconnect fault and verify temperature becomes null / disconnected.", "Fault injector idle", {"fault_type": "sensor_disconnect"}, "sensor_status == disconnected and temp == None"),
            ("TC-006", "UDS-Style Diagnostic Services (0x10/0x19/0x22)", "diagnostic_response", "Verify positive responses for simulated SessionControl, ReadDTC, and ReadDID.", "ECU online", {"sids": ["0x10", "0x19", "0x22"]}, "Positive responses 0x50, 0x59, 0x62"),
            ("TC-007", "Abnormal Low-Voltage Rail Test", "abnormal_voltage", "Simulate under-voltage sag and assert supply drops below critical limit (P0562 zone).", "Fault injector available", {"fault_type": "low_voltage"}, "Voltage <= profile critical low threshold"),
            ("TC-008", "Temperature Critical Threshold Trigger", "temperature_threshold", "Validate thermal threshold evaluator detects over-temperature condition (P0217).", "Diagnostics rules loaded", {"delta_above_crit": 6.0}, "Over-temp condition triggers P0217"),
            ("TC-009", "ECU Communication Timeout Handling", "comm_timeout", "Simulate ECU timeout state and verify negative response with timeout NRC.", "ECU available", {"comm_status": "timeout"}, "Negative response containing TIMEOUT"),
            ("TC-010", "Fault Recovery & Nominal Reset Test", "recovery_reset", "Reset equipment after thermal fault injection and confirm telemetry returns near nominal.", "Equipment in fault state", {"reset": True}, "sensor_status == ok and temp near nominal"),
        ]
        for code, name, cat, desc, pre, inp, exp in cases:
            db.add(
                TestCase(
                    test_code=code,
                    suite_id=suite.id,
                    name=name,
                    category=cat,
                    description=desc,
                    preconditions=pre,
                    input_conditions=inp,
                    expected_result=exp,
                    target_ecu_type="ALL",
                )
            )
        db.commit()
    logger.info("TWINX database seed check complete.")
