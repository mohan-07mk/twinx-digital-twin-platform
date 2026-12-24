# TWINX Technical Interview Guide

Use this guide when demonstrating **TWINX** to automotive (Visteon, Bosch), industrial (KONE), AI, and enterprise software interviewers.

## 1. 60-Second Elevator Pitch
> "TWINX is a software-simulated Digital Twin and Predictive Diagnostics platform that runs both automotive ECUs (Engine ECU, EV BMS, BCM with virtual CAN/DBC and a UDS-style subset) and industrial equipment (traction elevator, 3-phase induction motor) on one unified FastAPI + React + Scikit-learn architecture. Every anomaly flows end-to-end from physics-inspired simulation → live WebSocket telemetry → virtual CAN decoding → Isolation Forest & Random Forest inference → DTC/alert generation → explainable maintenance recommendations → downloadable PDF/CSV reports."

## 2. Architecture Talking Points
- **Unified Multi-Domain Core:** Industrial 400V motors and automotive 12V ECUs share one normalized feature schema (`temp_norm`, `vib_norm`, `volt_low_margin`, etc.) so one ML model pair generalizes across voltage/thermal scales.
- **Non-Blocking Simulation Engine:** Runs inside `asyncio.to_thread()` protected by `threading.RLock()`, preventing FastAPI event-loop stalls and race conditions between background ticks and synchronous fault/scenario triggers.
- **Graceful Hardware-Free Fallbacks:** Uses `python-can` virtual bus and `cantools` when installed (`backend/requirements-can.txt`), falling back cleanly to a pure-Python internal CAN queue and Intel little-endian DBC parser—always labeling `hardware_connected: false`.
- **Honest AI/ML Engineering:** Caught and eliminated temporal autocorrelation leakage during audit by switching to disjoint train (`seed=42`) and test (`seed=1337`) trajectories. Explicitly documents that synthetic metrics (`IsoForest F1=0.8644`, `RF F1=1.0000`) are NOT real-world fleet accuracy.

## 3. Suggested 5-Minute Live Demo Flow
1. **Login (`LoginPage`):** Show clean auth without prefilled credentials; sign in with provisioned admin account.
2. **Overview Dashboard:** Highlight the 8 KPIs, 6 live Recharts streams updating over WebSocket, and healthy `ELV-001`.
3. **Trigger Fault Scenario:** Click *Scenario 2: Elevator Motor Overheating* or *Scenario 5: CAN Communication Interruption*. Point out health score drop, active DTC (`P0217` / `U0100`), and live alert.
4. **Virtual ECU Lab & CAN Analyzer:** Inspect live decoded `0x100`/`0x200`/`0x300` frames, send simulated UDS `0x19` (`ReadDTCInformation`), confirm positive `0x59` response (or timeout NRC on bus-off), and clear DTCs (`0x14`).
5. **AI Diagnostics & Automated Testing:** Show leak-free confusion matrix and feature importances, then run the 10-case automated ECU suite (`TC-001`–`TC-010`) and download a real PDF report.

## 4. Tough Interview Questions & Answers
- **Q: Is this full ISO 14229 UDS compliant?**  
  *No—it implements a documented software-simulated subset (`0x10`, `0x14`, `0x19`, `0x22`, `0x3E`) for SIL testing and diagnostics demonstration.*
- **Q: How did you prevent ML data leakage?**  
  *We noticed consecutive simulation ticks share thermal inertia. We separated dataset generation into disjoint random seeds (`42` for train, `1337` for test), fit `StandardScaler` only on train, and fit `IsolationForest` only on normal training samples.*
- **Q: How does it handle horizontal scaling?**  
  *Current simulation state and rate-limiting buckets are in-process (ideal for single-node demo/staging). For multi-replica production, rate limits move to Redis and simulation ticks decouple into a dedicated worker publishing over MQTT/Kafka.*
