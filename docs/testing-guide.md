# TWINX Testing Guide

## Backend Automated Tests (Pytest)

Run the full backend test suite covering auth, equipment CRUD, physics sensor simulation, CAN DBC round-trips, simulation controls, all 7 scenarios, fault injection → DTC → ML → maintenance flow, UDS-style ECU services, the 10-case automated ECU suite, PDF/CSV report exports, and WebSocket connectivity:

```bash
pytest backend/tests/test_twinx_backend.py -v
```

## ML Model Retraining & Evaluation

Regenerate the reproducible synthetic dataset, retrain Isolation Forest + Random Forest models, and update `ml/evaluation/metrics.json`:

```bash
python ml/training/train_models.py
```

## Automated ECU Validation Suite (via UI or API)

From the dashboard, navigate to **Automated Testing** and click **Execute Test Suite**, or call:

```bash
curl -X POST http://localhost:8000/api/tests/execute -H "Content-Type: application/json" -d "{\"suite_id\": 1}"
```

## Frontend Type-Check & Production Build

```bash
cd frontend
npm run lint
npm run build
```
