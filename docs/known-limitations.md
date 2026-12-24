# TWINX Known Limitations

This document transparently lists current engineering boundaries so reviewers and interviewers can accurately assess platform scope.

1. **Software-Only Hardware Simulation:** No physical CAN transceiver, OBD-II dongle, ECU hardware, elevator PLC, or induction motor is connected. All CAN frames, sensor readings, and UDS-style responses are generated in software (`hardware_connected: false`).
2. **Optional `python-can` / `cantools` Libraries:** Included via `backend/requirements-can.txt`. When not installed in the host Python environment, TWINX seamlessly runs its pure-Python internal virtual CAN bus (`virtual_internal`) and Intel little-endian DBC parser (`pure_python_fallback`).
3. **UDS-Style Subset Only:** Supports `0x10` (SessionControl), `0x14` (ClearDTC), `0x19` (ReadDTC), `0x22` (ReadDID), and `0x3E` (TesterPresent). Does **not** claim full ISO 14229 compliance (no SecurityAccess `0x27`, RoutineControl `0x31`, or ISO-TP multi-frame transport).
4. **Synthetic ML Dataset:** Models are trained on reproducible synthetic trajectories (`ml/datasets/twinx_synthetic_telemetry.csv`). Even with leak-free disjoint seeds (`42` train / `1337` test), synthetic classes are cleaner than noisy real-world fleet telemetry and must be retrained before production field deployment.
5. **Heuristic Maintenance Windows:** Predictive maintenance uses explainable sensor margin/trend indicators and fault frequency rules rather than certified remaining useful life (RUL) survival models.
6. **Single-Process State:** Background simulation loop and in-memory IP rate-limit buckets are designed for a single backend worker. Multi-worker horizontal scaling requires Redis rate limiting and an external message broker (e.g., MQTT/Mosquitto).
7. **Local Docker Execution:** Dockerfiles and dev/prod Compose configs are provided and statically validated, but container builds could not be executed locally because Docker is not installed on this workstation.
8. **Playwright E2E Browser Execution:** Playwright test spec (`frontend/e2e/twinx.spec.ts`) is included and gated on `E2E_PASSWORD` with running dev servers; Vitest + React Testing Library cover automated unit/component/page verification in CI without needing running servers or browser downloads.
