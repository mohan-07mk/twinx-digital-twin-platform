# Contributing to TWINX

Thank you for your interest in contributing to **TWINX – AI-Powered Digital Twin & Predictive Diagnostics Platform**.

## Development Setup

1. Fork and clone the repository:
   ```bash
   git clone https://github.com/<your-username>/twinx-digital-twin-platform.git
   cd twinx-digital-twin-platform
   ```
2. Copy `.env.example` to `.env` and configure local values (never commit `.env` or `.db` files).
3. Install backend dependencies:
   ```bash
   cd backend
   pip install -r requirements.txt
   # Optional virtual CAN + DBC libraries:
   # pip install -r requirements-can.txt
   ```
4. Install frontend dependencies:
   ```bash
   cd ../frontend
   npm install
   ```

## Engineering Standards

- **Simulation Transparency:** Any simulated automotive/industrial interface (CAN, ECU, DBC, UDS-style diagnostics, synthetic ML datasets) must remain clearly labeled as software simulation—never presented as physical hardware validation or certified ISO 14229 compliance.
- **Security:** Never hardcode passwords, JWT secrets, or API keys. All mutating backend routes must enforce JWT authentication and RBAC via `require_roles(...)`.
- **ML Hygiene:** Any dataset or model change must keep disjoint train/test splits to avoid temporal autocorrelation leakage.

## Verification Before Opening a Pull Request

```bash
# Backend tests
pytest backend/tests/test_twinx_backend.py -v

# Frontend unit/integration tests, lint, and production build
cd frontend
npm test
npm run lint
npm run build
```

## Pull Request Workflow

1. Create a feature branch (`git checkout -b feat/your-feature`).
2. Keep commits focused and descriptive (`feat:`, `fix:`, `docs:`, `test:`).
3. Include actual test output summary in your PR description.
