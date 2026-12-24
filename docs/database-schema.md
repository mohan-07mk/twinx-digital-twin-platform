# TWINX Database Schema

TWINX defines **17 normalized relational tables** via SQLAlchemy ORM (`backend/app/models/entities.py`), compatible with both **PostgreSQL / Supabase** (production) and **SQLite** (zero-config local default).

1. `users` — Authenticated users, bcrypt password hashes, RBAC roles (`admin`, `engineer`, `viewer`).
2. `equipment` — Virtual digital twin inventory (`industrial_elevator`, `industrial_motor`, `automotive_ecu`, `automotive_bms`).
3. `equipment_configurations` — Per-twin sampling intervals, speeds, nominal values, sensor limits, and noise configs.
4. `simulations` — Current state (`running`, `paused`, `stopped`), mode, active scenario, tick counter.
5. `sensor_telemetry` — Indexed time-series sensor snapshots (retention-pruned to prevent unbounded growth).
6. `ecu_modules` — Virtual ECU, BMS, and BCM module states, heartbeat, and communication/diagnostic status.
7. `ecu_signals` — Live scaled ECU signals with bounds and validity status.
8. `can_messages` — Virtual CAN frame log with arbitration ID, DLC, hex payload, and decoded DBC signals.
9. `diagnostic_trouble_codes` — Active and cleared DTC records with severity, timestamps, and JSON details.
10. `anomaly_events` — ML anomaly detection outputs, fault categories, scores, and parameter explanations.
11. `maintenance_records` — Explainable health assessments, risk ratings, priority, and maintenance windows.
12. `test_suites` — Reusable automated validation suites.
13. `test_cases` — Structured test case definitions (preconditions, inputs, expected results).
14. `test_executions` — Run history with PASS/FAIL/ERROR status, expected vs. actual values, and duration.
15. `fault_injections` — Active and cleared controlled fault injection events.
16. `system_alerts` — Severity-indexed operational alerts with acknowledgment tracking.
17. `audit_logs` — Security and operation audit trail linking actors, actions, and entities.
