# TWINX Reproducible Demo Scenarios

All 7 workflows run end-to-end across **Simulation → Telemetry → ML Anomaly Detection → DTC Diagnosis → Alert → Report**.

| # | Workflow | Trigger / Endpoint | Expected Outcome |
|---|---|---|---|
| **1** | **Healthy Elevator Monitoring** | `POST /api/simulation/scenarios/trigger` (`scenario_1_healthy_elevator`) | `ELV-001` online, `sensor_status=ok`, temp ~48°C, health score > 90%, 0 active DTCs. |
| **2** | **Elevator Overheating** | `scenario_2_elevator_overheating` | Winding temperature rises above `85°C` critical limit → DTC `P0217`, ML `high_temperature`, critical alert, health drop. |
| **3** | **Motor Vibration Anomaly** | `scenario_3_motor_vibration` | `MTR-001` vibration spikes above `8.0 mm/s` → DTC `C1201`, ML `excessive_vibration`, bearing maintenance recommendation. |
| **4** | **ECU Low-Voltage Fault** | `scenario_4_low_voltage_ecu` | `ECU-ENG-001` 12V rail sags below `11.2V` → DTC `P0562`, ML `low_voltage`, warning/critical alert. |
| **5** | **CAN Communication Interruption** | `scenario_5_can_interruption` | Virtual CAN emits error frames, `is_bus_off=true` with `bus_off_sources=["ECU-ENG-001"]`, DTC `U0100`, ECU `comm_status=bus_off`, UDS returns timeout NRC. |
| **6** | **Battery System Abnormality** | `scenario_7_battery_abnormality` | `BMS-EV-001` discharge current exceeds `210A` with thermal rise → DTC `B2100`, ML `high_current`, urgent maintenance priority. |
| **7** | **Automated ECU Validation** | `POST /api/tests/execute` (`suite_id=1`) or UI **Automated Testing** page | Runs `TC-001` through `TC-010` (startup, CAN DBC round-trip, sensor completeness, ranges, fault injection, UDS `0x10/0x19/0x22`, low voltage, thermal limit, comm timeout, recovery). Expected: `10/10 PASS`, downloadable PDF/CSV report. |

*(Bonus Scenario 6 in `scenarios.json`: `scenario_6_sensor_failure` injects open-circuit temperature disconnect → `temperature=null`, DTC `P0113`, ML `sensor_malfunction`.)*

## Reset Between Scenarios
Click **Reset All Equipment** on the **Fault Injection** page or call:
```bash
curl -X POST http://localhost:8000/api/faults/reset -H "Authorization: Bearer <TOKEN>" -H "Content-Type: application/json" -d "{}"
```
