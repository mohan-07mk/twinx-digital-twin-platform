# TWINX API Documentation

Interactive OpenAPI/Swagger documentation is served live at `http://localhost:8000/docs` when the backend is running.

## Endpoints Summary

| Group | Method | Path | Description |
|---|---|---|---|
| Auth | POST | `/api/auth/register` | Register new user account |
| Auth | POST | `/api/auth/login` | Authenticate & receive JWT bearer token |
| Auth | GET | `/api/auth/me` | Current authenticated user profile |
| Equipment | GET/POST | `/api/equipment` | List / create virtual equipment |
| Equipment | GET/PUT/DELETE | `/api/equipment/{id}` | Retrieve / update / delete equipment |
| Equipment | GET | `/api/equipment/profiles` | List simulation profiles |
| Simulation | GET | `/api/simulation/status` | State of all equipment simulations |
| Simulation | POST | `/api/simulation/{start\|pause\|resume\|stop\|reset\|configure}` | Control simulation execution |
| Simulation | GET | `/api/simulation/scenarios` | List 7 reproducible demonstration scenarios |
| Simulation | POST | `/api/simulation/scenarios/trigger` | Execute scenario end-to-end |
| Telemetry | GET | `/api/telemetry` | Latest telemetry samples |
| Telemetry | GET | `/api/telemetry/{equipment_id}` | Recent telemetry for one twin |
| Telemetry | GET | `/api/telemetry/history` | Paginated telemetry history |
| Virtual ECU | GET | `/api/ecu` | List ECU / BMS / BCM modules |
| Virtual ECU | GET | `/api/ecu/{id}/signals` | Live decoded signals |
| Virtual ECU | GET | `/api/ecu/{id}/dtcs` | DTC history for ECU |
| Virtual ECU | POST | `/api/ecu/{id}/clear-dtc` | Clear active DTCs |
| Virtual ECU | POST | `/api/ecu/{id}/uds` | Send simulated UDS-style service (`0x10`, `0x14`, `0x19`, `0x22`, `0x3E`) |
| CAN | GET | `/api/can/status` | Virtual bus & DBC parser status |
| CAN | GET | `/api/can/messages` | Live/filtered virtual CAN frames |
| CAN | GET | `/api/can/history` | Paginated CAN history |
| CAN | POST | `/api/can/send` | Transmit virtual CAN frame |
| AI / ML | GET | `/api/ai/model-metrics` | Actual evaluation metrics from trained models |
| AI / ML | POST | `/api/ai/detect` / `/api/ai/predict` | Run Isolation Forest + Random Forest inference |
| AI / ML | GET | `/api/ai/anomalies` | Logged anomaly events |
| Maintenance | GET | `/api/maintenance` | Latest assessment per equipment |
| Maintenance | POST | `/api/maintenance/recommend` | Re-evaluate equipment maintenance |
| Maintenance | GET | `/api/maintenance/history` | Assessment history |
| Testing | GET | `/api/tests` | List automated test suites & cases |
| Testing | POST | `/api/tests/execute` | Execute automated validation suite |
| Testing | GET | `/api/tests/results` | Execution result history |
| Testing | GET | `/api/tests/reports?format={pdf\|csv}` | Download test report |
| Faults | POST | `/api/faults/inject` | Inject controlled fault scenario |
| Faults | POST | `/api/faults/reset` | Clear faults & restore nominal state |
| Faults | GET | `/api/faults/history` | Fault injection history |
| Reports | GET | `/api/overview` | Dashboard KPIs & latest events |
| Reports | GET | `/api/reports/export?report_type=...&format={pdf\|csv}` | Export PDF or CSV report |
| Alerts | GET | `/api/alerts` | System alerts |
| Alerts | POST | `/api/alerts/{id}/ack` | Acknowledge alert |
| Audit | GET | `/api/audit-logs` | Security & operations audit trail |
| Stream | WS | `/ws/telemetry` | Live telemetry & CAN frame broadcast |
