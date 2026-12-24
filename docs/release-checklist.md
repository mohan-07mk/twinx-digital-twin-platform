# TWINX Release Checklist

## Pre-Release Code & Security Verification
- [x] All mutating REST endpoints require JWT auth + RBAC (`admin` / `engineer`).
- [x] Admin-only endpoints (`GET /api/audit-logs`, `DELETE /api/equipment/{id}`) reject non-admins (`403`).
- [x] Self-registration rejects `role="admin"` escalation (`422`).
- [x] No hardcoded passwords in production config or `LoginPage.tsx`.
- [x] Production startup guard (`validate_runtime_security()`) enforces strong `SECRET_KEY`, explicit CORS origins, and explicit seed passwords when `SEED_DEMO_DATA=true`.
- [x] WebSocket `/ws/telemetry` validates JWT token when provided and requires it in production.
- [x] Rate limiter performs stale-IP bucket eviction.
- [x] Per-equipment CAN `bus_off_sources` isolation verified.

## Testing & Quality Gates
- [x] Backend pytest suite executed (`pytest backend/tests/test_twinx_backend.py -v`).
- [x] Frontend Vitest + React Testing Library suite executed (`npm test`).
- [x] Frontend TypeScript strict check (`npm run lint`) passes with 0 errors.
- [x] Frontend production build (`npm run build`) completes cleanly with route-based code splitting.
- [x] Alembic baseline migration (`0001_initial_schema`) verified via `alembic upgrade head`.
- [x] DBC boundary & overlap check verified across `0x100`, `0x200`, `0x300`, `0x400`.
- [x] Leak-free ML training/evaluation pipeline verified (disjoint seeds `42` and `1337`).

## Deployment Artifacts
- [x] `.env.example` and `.env.production.example` present with placeholder secrets.
- [x] `docker-compose.dev.yml` and `docker-compose.prod.yml` separated cleanly.
- [x] `backend/requirements-can.txt` optional `python-can` / `cantools` profile provided.
- [x] `docs/interview-guide.md`, `docs/demo-scenarios.md`, `docs/known-limitations.md` created.

## Before Deploying to Production Host
- [ ] Generate unique `SECRET_KEY` (`python -c "import secrets; print(secrets.token_urlsafe(48))"`).
- [ ] Provision managed PostgreSQL / Supabase database and TLS reverse proxy (HTTPS/`wss://`).
- [ ] Run `docker compose -f docker-compose.prod.yml up --build -d`.
- [ ] Confirm `/health` returns `{"status":"healthy"}` and `/api/ai/model-metrics` shows `models_loaded: true`.
