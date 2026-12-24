# TWINX System Architecture

TWINX uses a unified, modular monorepo architecture where both **Automotive Engineering** (Engine ECU, EV BMS, BCM, virtual CAN bus) and **Industrial Equipment Engineering** (traction elevator, 3-phase induction motor) run on the exact same simulation, telemetry, diagnostics, AI/ML, and reporting core.

```mermaid
flowchart TD
    UI["React + TypeScript Dashboard (Vite / Tailwind / Recharts)"]
    API["FastAPI REST API + WebSocket (/ws/telemetry)"]
    SIM["Digital Twin Engine & Sensor Simulator"]
    ECU["Virtual ECU Manager (ECU / BMS / BCM) + UDS-style Subset"]
    CAN["Virtual CAN Simulator + DBC Parser (cantools / pure-Python fallback)"]
    DIAG["Rule-Based Diagnostics Engine (DTC Catalog)"]
    AI["AI/ML Service (Isolation Forest + Random Forest + Rule Fallback)"]
    MAINT["Predictive Maintenance & Health Scoring Engine"]
    TEST["Automated ECU Testing & Validation Framework (10 Categories)"]
    DB["SQLAlchemy ORM (PostgreSQL / SQLite local default)"]
    REP["PDF (ReportLab) & CSV Report Generator"]

    UI <--> API
    API --> SIM
    API --> ECU
    API --> CAN
    API --> TEST
    API --> REP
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

## Software-Only Simulation Boundaries

All hardware interfaces in TWINX are explicitly software-simulated:
- **CAN Bus**: Uses `python-can` virtual bus when installed, or a pure-Python internal bus queue. No physical CAN transceiver is required or claimed.
- **DBC Decoding**: Uses `cantools` when installed, or a built-in little-endian DBC parser reading `simulation/dbc/twinx_vehicle.dbc`.
- **UDS-Style Diagnostics**: Implements a documented subset (`0x10`, `0x14`, `0x19`, `0x22`, `0x3E`). Does **not** claim full ISO 14229 compliance.
- **ML Models**: Trained on a reproducible synthetic telemetry dataset (`ml/datasets/twinx_synthetic_telemetry.csv`) generated from equipment-specific physics-inspired profiles.
- **Maintenance Windows**: Explainable heuristic triage windows combining sensor margins, trends, operating hours, DTCs, and ML anomaly events—not certified remaining useful life (RUL) forecasts.
