# TWINX — AI-Powered Digital Twin & Predictive Diagnostics Platform

> **AI-Powered Digital Twin and Predictive Diagnostics Platform for Automotive ECUs and Industrial Equipment.**

[![Python 3.12+](https://img.shields.io/badge/Python-3.12+-00D1FF?style=flat-square)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-00D1FF?style=flat-square)](https://fastapi.tiangolo.com/)
[![React 18](https://img.shields.io/badge/React-18-61DAFB?style=flat-square)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.7-3178C6?style=flat-square)](https://www.typescriptlang.org/)
[![Scikit-learn](https://img.shields.io/badge/Scikit--learn-IsolationForest%20%2B%20RF-B6FF00?style=flat-square)](https://scikit-learn.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?style=flat-square)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square)](https://www.docker.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-slate?style=flat-square)](LICENSE)

**Repository:** [`mohan-07mk/twinx-digital-twin-platform`](https://github.com/mohan-07mk/twinx-digital-twin-platform)  
**Topics:** `digital-twin` · `predictive-maintenance` · `automotive-software` · `virtual-ecu` · `can-bus` · `machine-learning` · `anomaly-detection` · `python` · `fastapi` · `react` · `typescript` · `industrial-iot`

---

## 🚀 Live Demo

**[Open Live TWINX Dashboard → https://twinx-digital-twin-platform.vercel.app](https://twinx-digital-twin-platform.vercel.app)**

- **Live Frontend:** [https://twinx-digital-twin-platform.vercel.app](https://twinx-digital-twin-platform.vercel.app)
- **Backend API:** [https://twinx-digital-twin-platform.onrender.com](https://twinx-digital-twin-platform.onrender.com) · [Interactive API Docs (`/docs`)](https://twinx-digital-twin-platform.onrender.com/docs)

The production platform is deployed and supports Digital Twin simulation, live telemetry, virtual CAN/ECU diagnostics, AI-powered anomaly detection, predictive maintenance recommendations, automated ECU validation, and downloadable PDF/CSV reports.

> *Note: On the free/starter Render tier, the first request after inactivity may take a few seconds while the backend instance wakes up.*

### Deployment Architecture

| Component | Hosting Platform | Role |
|---|---|---|
| **Frontend** | **Vercel** | React 18 + TypeScript + Vite SPA ([twinx-digital-twin-platform.vercel.app](https://twinx-digital-twin-platform.vercel.app)) |
| **Backend** | **Render** | FastAPI REST API, WebSocket stream, simulation engine & ML inference ([twinx-digital-twin-platform.onrender.com](https://twinx-digital-twin-platform.onrender.com)) |
| **Database** | **Supabase PostgreSQL** | Managed relational storage for all 17 Alembic-migrated tables |

```mermaid
flowchart LR
    User["Browser Client"] -->|HTTPS / WSS| Vercel["Frontend — Vercel (React + Vite)"]
    Vercel -->|REST API + JWT| Render["Backend — Render (FastAPI + Uvicorn)"]
    Vercel -->|Live Telemetry WS| Render
    Render -->|SQLAlchemy + Alembic| Supabase["Database — Supabase PostgreSQL"]
```

---

## 1. Project Overview

**TWINX** is an end-to-end, software-simulated **Digital Twin, Virtual ECU/CAN, AI Anomaly Detection, and Predictive Maintenance Platform** designed to showcase production-oriented software engineering across both **Automotive Engineering** (Engine ECU, EV BMS, BCM, virtual CAN/DBC, DTCs, UDS-style subset) and **Industrial Equipment Engineering** (traction elevator, 3-phase induction motor).

> **Simulation Transparency:** No physical hardware is required or connected (`hardware_connected: false`). All sensor readings, CAN bus frames, DTCs, and UDS-style responses are software simulations. Optional `python-can` and `cantools` libraries are supported via `backend/requirements-can.txt`; pure-Python fallbacks operate automatically when absent.

---

## 2. Problem Statement & Objectives

Modern automotive electronics and industrial automation workflows suffer from siloed diagnostic tooling, expensive hardware-in-the-loop (HIL) benches, and reactive maintenance alarms. TWINX demonstrates a unified software platform that:

1. Simulates virtual automotive ECUs and industrial equipment using correlated physics-inspired profiles.
2. Generates, encodes, and decodes virtual CAN bus frames against a real DBC file (`simulation/dbc/twinx_vehicle.dbc`).
3. Streams live telemetry over authenticated WebSockets (`/ws/telemetry`).
4. Detects anomalies and classifies faults with real trained **Isolation Forest** + **Random Forest** models (with rule-based fallback).
5. Produces DTCs, system alerts, explainable health scores, and heuristic maintenance windows.
6. Executes 10-category automated ECU validation suites and exports downloadable **PDF** and **CSV** reports.

---

## 3. Key Features

- **Digital Twin Engine** — `ELV-001` (Industrial Elevator), `MTR-001` (75 kW Induction Motor), `ECU-ENG-001` (Automotive Engine ECU), and `BMS-EV-001` (EV 400V Traction BMS) with start/pause/resume/stop/reset, speed control (`0.5x–5x`), and normal/warning/fault modes.
- **Physics-Inspired Sensor Simulator** — Generates temperature (°C), vibration (mm/s), voltage (V), current (A), RPM, pressure (Bar), speed (km/h), and battery SOC (%) with duty cycles, thermal inertia, Gaussian noise, spikes, drift, and open-circuit disconnect simulation.
- **Virtual ECU Lab & CAN Analyzer** — Models `ECU-PT-01` (`0x100`), `BMS-HV-01` (`0x200`), and `BCM-CH-01` (`0x300`) with live signal monitoring, per-equipment `bus_off_sources` isolation, DTC history/clearing, custom virtual frame TX, and a documented UDS-style subset (`0x10`, `0x14`, `0x19`, `0x22`, `0x3E`).
- **AI/ML Diagnostics** — Reproducible 5,760-row synthetic dataset split across disjoint simulation trajectories (`seed=42` train / `seed=1337` test) to eliminate temporal autocorrelation leakage. Persisted with Joblib and evaluated honestly in `ml/evaluation/metrics.json`.
- **Predictive Maintenance Engine** — Explainable 0–100 health index combining sensor margins, thermal/vibration trends, operating hours, active DTCs, and ML anomalies into priority/risk triage windows.
- **Automated ECU Validation Framework** — 10 SIL test cases (`TC-001`–`TC-010`) covering startup, CAN DBC round-trip, sensor completeness, ranges, fault injection, UDS-style responses, abnormal voltage, thermal thresholds, comm timeout, and recovery/reset.
- **Controlled Fault Injection & 7 Demo Scenarios** — Full end-to-end flow: `Simulation → Telemetry → Detection → Diagnosis → Alert → Report`.
- **Security & Observability** — bcrypt password hashing, JWT auth, RBAC (`admin`, `engineer`, `viewer`), production startup security guards, stale-IP-evicting rate limiting, and audit logging.
- **Reports** — Real downloadable PDF (ReportLab) and CSV exports across health, diagnostics, anomalies, maintenance, and test execution runs.

---

## 4. Complete Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 18, TypeScript, Vite (route-based lazy loading + vendor chunks), Tailwind CSS, Recharts, Lucide React, React Router, Axios |
| **Backend** | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.0 ORM, Alembic, Uvicorn, WebSockets, ReportLab, bcrypt, PyJWT |
| **Database** | PostgreSQL 16 / Supabase (production) · SQLite WAL (zero-config local dev) |
| **AI / ML** | NumPy, Pandas, Scikit-learn (`IsolationForest`, `RandomForestClassifier`, `StandardScaler`), Joblib |
| **Simulation / CAN** | Custom sensor simulator, `twinx_vehicle.dbc`, optional `python-can` + `cantools` (`backend/requirements-can.txt`) with pure-Python fallbacks |
| **Testing** | Pytest, HTTPX, Vitest, React Testing Library, jsdom, Playwright E2E spec |
| **DevOps / Hosting** | Docker, Docker Compose (dev & prod), Nginx, Render Blueprint (`render.yaml`), Vercel (`frontend/vercel.json`), Netlify (`frontend/netlify.toml`) |

---

## 5. System Architecture

```mermaid
flowchart TD
    UI["React + TypeScript Dashboard (Lazy-Loaded Routes)"]
    API["FastAPI REST API (JWT + RBAC) + WebSocket (/ws/telemetry)"]
    SIM["Digital Twin Engine (asyncio.to_thread + RLock)"]
    SNS["Physics-Inspired Sensor Simulator"]
    ECU["Virtual ECU Manager (ECU / BMS / BCM) + UDS-Style Subset"]
    CAN["Virtual CAN Simulator + DBC Parser (twinx_vehicle.dbc)"]
    DIAG["Diagnostics Engine (DTC Catalog + Alerts)"]
    AI["AI/ML Service (Isolation Forest + Random Forest)"]
    MAINT["Predictive Maintenance Engine"]
    TEST["Automated ECU Test Runner (10 Categories)"]
    DB["SQLAlchemy ORM + Alembic (17 Tables)"]
    REP["PDF (ReportLab) & CSV Reports"]

    UI <--> API
    API --> SIM
    API --> ECU
    API --> CAN
    API --> TEST
    API --> REP
    SIM --> SNS
    SIM --> CAN
    SIM --> ECU
    SIM --> DIAG
    SIM --> AI
    DIAG --> MAINT
    AI --> MAINT
    SIM --> DB
    ECU --> DB
    CAN --> DB
    DIAG --> DB
    AI --> DB
    MAINT --> DB
    TEST --> DB
    REP --> DB
```

---

## 6. Module-Wise Explanations

- `backend/app/core/` — Pydantic settings, production security guards, database engine, bcrypt/JWT helpers, structured audit logger.
- `backend/app/models/` — 17 normalized relational tables (`users`, `equipment`, `equipment_configurations`, `simulations`, `sensor_telemetry`, `ecu_modules`, `ecu_signals`, `can_messages`, `diagnostic_trouble_codes`, `anomaly_events`, `maintenance_records`, `test_suites`, `test_cases`, `test_executions`, `fault_injections`, `system_alerts`, `audit_logs`).
- `backend/app/simulation/` — Equipment profiles, continuous sensor simulator, thread-safe background digital twin loop, and 7 demo scenarios.
- `backend/app/can/` — DBC loader (`cantools` / pure-Python Intel parser) and virtual CAN simulator with per-equipment `bus_off_sources` isolation.
- `backend/app/ecu/` — Virtual ECU signal synchronization and simulated UDS-style diagnostic services.
- `backend/app/diagnostics/` — Threshold & fault evaluator generating OBD/custom DTCs and deduplicated system alerts.
- `backend/app/ai/` — Shared profile-normalized feature extraction and Joblib model inference (`n_jobs=1`, single-pass `decision_function`).
- `backend/app/maintenance/` — Explainable health index, contributing factors, risk ratings, and heuristic maintenance windows.
- `backend/app/testing/` — Reusable automated test engine covering 10 validation categories.
- `backend/app/services/` — Idempotent DB seeding and ReportLab PDF / CSV export service.
- `backend/alembic/` — Baseline schema migration (`0001_initial_schema`).
- `ml/` — Reproducible dataset generator (`train_models.py`), CSV dataset, Joblib models, and `metrics.json`.
- `simulation/` — `dbc/twinx_vehicle.dbc`, `profiles/equipment_profiles.json`, `scenarios/scenarios.json`.
- `frontend/src/` — Lazy-loaded React dashboard (11 engineering modules + LoginPage), WebSocket context, and Vitest/RTL test suite.

---

## 7. Installation & Running Locally

### Prerequisites
- Python 3.12+
- Node.js 20+ and npm

### 1. Clone & Configure Environment
```bash
git clone https://github.com/<your-username>/twinx-digital-twin-platform.git
cd twinx-digital-twin-platform
cp .env.example .env
```

### 2. Backend Setup & Run
```bash
cd backend
pip install -r requirements.txt
# Optional virtual CAN + DBC libraries:
# pip install -r requirements-can.txt

# Apply Alembic baseline migration
alembic upgrade head

# Set explicit local seed passwords (PowerShell example)
$env:DEFAULT_ADMIN_PASSWORD="YourStrongAdminPassword!"
$env:DEFAULT_ENGINEER_PASSWORD="YourStrongEngineerPassword!"

# Start FastAPI backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
- **API Docs (Swagger):** `http://localhost:8000/docs`
- **WebSocket Stream:** `ws://localhost:8000/ws/telemetry` (supports `?token=<JWT>`; required in production)

### 3. Frontend Setup & Run
```bash
cd frontend
npm install
npm run dev
```
- **Dashboard:** `http://localhost:5173`

---

## 8. ML Model Training & Actual Metrics

Pre-trained Joblib artifacts are included under `ml/models/`. To regenerate the dataset and retrain:
```bash
python ml/training/train_models.py
```

Measured on **disjoint simulation runs** (`seed=42` train: `4,320` rows · `seed=1337` test: `1,440` rows) to prevent temporal autocorrelation leakage:
- **Isolation Forest** (unsupervised, fit only on normal training data): **Accuracy = `0.7896`**, **Precision = `0.9908`**, **Recall = `0.7667`**, **F1 = `0.8644`**
- **Random Forest Classifier** (8-class synthetic faults): **Weighted F1 = `1.0000`** *(reflects well-separated synthetic fault profiles, NOT expected real-world fleet accuracy)*

---

## 9. Simulation & Fault Injection Workflows

Seven reproducible end-to-end workflows are documented in [docs/demo-scenarios.md](docs/demo-scenarios.md):
1. Healthy industrial elevator monitoring (`scenario_1_healthy_elevator`)
2. Elevator motor overheating (`scenario_2_elevator_overheating` → `P0217`)
3. Industrial motor vibration anomaly (`scenario_3_motor_vibration` → `C1201`)
4. Low-voltage automotive ECU (`scenario_4_low_voltage_ecu` → `P0562`)
5. CAN communication interruption (`scenario_5_can_interruption` → `U0100`, `is_bus_off: true`)
6. EV battery system abnormality (`scenario_7_battery_abnormality` → `B2100`)
7. Automated ECU validation (`POST /api/tests/execute` → `TC-001`–`TC-010`)

*(Bonus: `scenario_6_sensor_failure` simulates open-circuit sensor disconnect → `P0113`.)*

---

## 10. Automated Testing

```bash
# Backend integration, security, CAN, ML & report tests (14/14 passing)
pytest backend/tests/test_twinx_backend.py -v

# Frontend unit & page tests (11/11 passing)
cd frontend && npm test

# TypeScript check & optimized production build (18.44 kB initial app shell)
cd frontend && npm run lint && npm run build

# Optional Playwright E2E spec (requires live backend + frontend and E2E_PASSWORD)
cd frontend && npm run test:e2e
```

---

## 11. API Documentation

- Live interactive OpenAPI/Swagger UI: `http://localhost:8000/docs` (when backend is running)
- Static endpoint reference: [docs/api-documentation.md](docs/api-documentation.md)
- Database schema (17 tables): [docs/database-schema.md](docs/database-schema.md)

---

## 12. Deployment Instructions

- **Production Docker Compose:** `docker compose -f docker-compose.prod.yml up --build -d` (see [docs/deployment-guide.md](docs/deployment-guide.md))
- **Cloud Split (Vercel / Netlify + Render + Supabase PostgreSQL):** Preconfigured via `render.yaml`, `frontend/vercel.json`, and `frontend/netlify.toml`.
- **Environment Reference & Troubleshooting:** [docs/production-environment.md](docs/production-environment.md) · [docs/deployment-troubleshooting.md](docs/deployment-troubleshooting.md)

---

## 13. Screenshots

Actual captures from the running TWINX application (`1440×900`):

| View | Screenshot |
|---|---|
| Login Page (No Hardcoded Credentials) | ![Login](screenshots/01_login.png) |
| Command Overview Dashboard | ![Overview](screenshots/02_overview.png) |
| Digital Twin Console | ![Digital Twin](screenshots/03_digital_twin.png) |
| Equipment Monitoring | ![Monitoring](screenshots/04_equipment_monitoring.png) |
| Virtual ECU Lab (Live Signals & UDS-Style Console) | ![Virtual ECU](screenshots/05_virtual_ecu.png) |
| CAN Bus Analyzer (Decoded Frames) | ![CAN Analyzer](screenshots/06_can_analyzer.png) |
| AI & ML Diagnostics | ![AI Diagnostics](screenshots/07_ai_diagnostics.png) |
| Predictive Maintenance | ![Maintenance](screenshots/08_predictive_maintenance.png) |
| Automated ECU Testing (10/10 PASS) | ![Testing](screenshots/09_automated_testing.png) |
| Fault Injection Engine | ![Fault Injection](screenshots/10_fault_injection.png) |
| Engineering Reports (PDF & CSV) | ![Reports](screenshots/11_reports.png) |

---

## 14. Project Demonstration Video

- **Status:** Production package ready; video recording pending publication.
- **Video Link:** *[Placeholder — insert published YouTube / Vimeo demo link here]*
- **Narration Script:** [docs/demo-video-script.md](docs/demo-video-script.md)
- **Recording Guide:** [docs/video-recording-guide.md](docs/video-recording-guide.md)
- **Editing Guide:** [docs/video-editing-guide.md](docs/video-editing-guide.md)

---

## 15. Known Limitations & Future Improvements

See [docs/known-limitations.md](docs/known-limitations.md) for full details:
- Software-only CAN/ECU simulation (`hardware_connected: false`), optional `python-can`/`cantools` profile.
- Simulated UDS-style subset (`0x10`, `0x14`, `0x19`, `0x22`, `0x3E`) — not full ISO 14229 compliance.
- Synthetic ML dataset — retraining on labeled real-world fleet data is required for field deployment.
- Heuristic maintenance triage windows (not certified RUL forecasting).
- Single-process simulation & in-memory rate limiting.

**Planned Improvements:** SocketCAN/PCAN adapters, ISO-TP multi-frame UDS (`0x27`, `0x31`), MQTT/Mosquitto streaming to a decoupled worker, TimescaleDB storage, Redis rate limiting, and automated CI/CD Playwright runs.

---

## 16. Additional Documentation

- [Final Engineering Audit](docs/final-engineering-audit.md)
- [Technical Interview Presentation & 15 Q&As](docs/interview-presentation.md)
- [Interview Quick Guide](docs/interview-guide.md)
- [Release Checklist](docs/release-checklist.md)
- [Testing Guide](docs/testing-guide.md)
- [Contributing Guidelines](CONTRIBUTING.md)

---

## 17. License

MIT License — see [LICENSE](LICENSE).
