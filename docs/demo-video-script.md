# TWINX Demo Video Narration Script (4:30)

**Video Title:** *TWINX – AI-Powered Digital Twin & Predictive Diagnostics Platform | Full Project Demonstration*  
**Target Audience:** Automotive (Visteon, Bosch), Industrial Automation (KONE), AI & Enterprise Software Engineers (Accenture, Wipro, TCS).  
**Tone:** Calm, technical, honest engineering walkthrough — no hype, no exaggeration.

---

### SCENE 1 – INTRODUCTION (`0:00 – 0:20`)
**On Screen:** Clean title card over the dark TWINX Overview background, subtle zoom onto the `TWINX` logo and architecture diagram (`docs/architecture.md`).  
**Narration:**
> "Hi, I'm demonstrating **TWINX** — a software-simulated Digital Twin, Virtual ECU, and Predictive Diagnostics platform built with FastAPI, React, TypeScript, and Scikit-learn. TWINX unifies two engineering domains on one architecture: automotive ECUs communicating over a virtual CAN bus, and industrial equipment like traction elevators and three-phase motors. Everything you see here is software simulation — no physical hardware is required."

---

### SCENE 2 – OVERVIEW DASHBOARD (`0:20 – 0:50`)
**On Screen:** Sign in on `LoginPage` → land on `OverviewPage`. Hover over KPI cards, live Recharts telemetry streams, and the `WS LIVE` badge.  
**Narration:**
> "After authenticating with JWT-based role access, the Command Overview streams live sensor telemetry over WebSockets from an asynchronous backend simulation loop. Across the top we track active twins, health scores, critical alerts, anomalies, pending maintenance, and active DTCs. Below, temperature, vibration, voltage, current, RPM, and health trend charts update continuously from actual SQLAlchemy-persisted readings — never hardcoded dashboard numbers."

---

### SCENE 3 – DIGITAL TWIN (`0:50 – 1:30`)
**On Screen:** Navigate to `Digital Twin`, switch between `ELV-001` (Industrial Elevator) and `MTR-001` (Induction Motor). Pause, change speed to `2.0x`, switch mode, resume, and inspect the 8 sensor readouts.  
**Narration:**
> "In the Digital Twin console, each unit runs a continuous, physics-inspired state machine with duty cycles, thermal inertia, and controlled Gaussian noise. Engineers can start, pause, resume, stop, reset to nominal, adjust simulation speed, or switch operating modes directly from the UI. Because the simulation runs in a worker thread via `asyncio.to_thread()` protected by a re-entrant lock, controls stay responsive even while multiple equipment twins tick simultaneously."

---

### SCENE 4 – VIRTUAL ECU AND CAN (`1:30 – 2:10`)
**On Screen:** Open `Virtual ECU Lab` → click `ECU-PT-01`, `BMS-HV-01`, `BCM-CH-01`. Send simulated UDS `0x19` (`ReadDTCInformation`) and `0x3E` (`TesterPresent`). Switch to `CAN Analyzer`, show decoded `0x100` / `0x200` / `0x300` frames and transmit a custom virtual frame.  
**Narration:**
> "Moving to the automotive side, the Virtual ECU Lab models an Engine Control Unit, Battery Management System, and Body Control Module. Here we can inspect live signals and issue a documented subset of UDS-style services — `0x10`, `0x14`, `0x19`, `0x22`, and `0x3E`. I should be clear: this does not claim full ISO 14229 compliance. In the CAN Analyzer, every frame is encoded and decoded against `twinx_vehicle.dbc`. When `python-can` and `cantools` aren't installed, TWINX falls back transparently to an internal virtual bus and pure-Python little-endian DBC parser — clearly labeled `virtual_internal` with hardware connected set to false."

---

### SCENE 5 – AI DIAGNOSTICS (`2:10 – 2:50`)
**On Screen:** Open `Fault Injection` → trigger `excessive_vibration` on `MTR-001` (or trigger `scenario_5_can_interruption` on `ECU-ENG-001`). Show health score drop, triggered DTC (`C1201` / `U0100`), then open `AI Diagnostics` to inspect the confusion matrix, feature importances, and logged anomaly explanation.  
**Narration:**
> "Next, let's inject a controlled bearing-vibration fault on our industrial motor. Immediately, telemetry spikes, the rule-based diagnostics engine raises DTC `C1201`, and our ML pipeline evaluates the normalized sensor vector. TWINX pairs an unsupervised Isolation Forest — trained only on normal samples — with a Random Forest fault classifier. During our engineering audit, we caught temporal autocorrelation leakage in our initial random split, so we rebuilt training and test sets from disjoint simulation seeds. On those leak-free synthetic test runs, Isolation Forest achieved an F1 of 0.8644. Because this data is synthetic, we explicitly document that it should not be treated as real-world fleet accuracy."

---

### SCENE 6 – AUTOMATED TESTING (`2:50 – 3:30`)
**On Screen:** Open `Automated Testing` → select `SUITE-ECU-CORE` and `ECU-PT-01` → click **Execute Test Suite**. Show all 10 cases (`TC-001`–`TC-010`) completing with `PASS`, actual results, and millisecond durations.  
**Narration:**
> "The Automated Testing module executes ten software-in-the-loop checks covering ECU startup, DBC encode/decode integrity, sensor completeness, nominal ranges, fault injection, UDS-style responses, abnormal voltage, thermal thresholds, communication timeout handling, and nominal recovery. Each run persists expected versus actual results and execution timing so engineers can export structured test reports anytime."

---

### SCENE 7 – PREDICTIVE MAINTENANCE AND REPORTS (`3:30 – 4:10`)
**On Screen:** Open `Predictive Maintenance` → click **Re-evaluate** on the faulted twin, point out contributing engineering factors and triage window. Open `Reports` → download a PDF and CSV report. Briefly show `Fault Injection` → **Reset All Equipment**.  
**Narration:**
> "Predictive Maintenance combines sensor threshold margins, thermal and vibration trends, active DTCs, and ML anomaly events into an explainable health score and heuristic triage window — not a certified remaining-useful-life forecast. From the Reports page, engineers can generate real ReportLab PDFs and CSV exports directly from database records for health, diagnostics, anomalies, maintenance, and test runs."

---

### SCENE 8 – CONCLUSION (`4:10 – 4:30`)
**On Screen:** Slide showing TWINX architecture diagram, tech stack badges (FastAPI, React, TypeScript, Scikit-learn, PostgreSQL, Docker, Alembic, Pytest, Vitest), test counts (`14/14` backend, `11/11` frontend), and GitHub URL placeholder.  
**Narration:**
> "To close, TWINX is backed by 14 passing backend pytest integration tests, 11 passing frontend Vitest tests, Alembic database migrations, route-based code splitting, and RBAC-hardened JWT security. You can explore the full source code, DBC file, ML evaluation metrics, and audit reports on GitHub at the link below. Thanks for watching."
