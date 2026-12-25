# TWINX Production Environment Reference

Every runtime setting is managed via environment variables parsed by Pydantic `BaseSettings` (`backend/app/core/config.py`) or Vite build-time env vars (`import.meta.env`).

## Backend Variables

| Variable | Required (Prod) | Default (Dev) | Purpose |
|---|---|---|---|
| `APP_ENV` | Yes (`production`) | `development` | Enables strict security checks in `validate_runtime_security()`. |
| `DEBUG` | No | `false` | Disables debug flags in production. |
| `SECRET_KEY` | **Yes** (`>= 32` random chars) | Dev placeholder (blocked in prod) | Signs and verifies JWT bearer tokens. |
| `JWT_ALGORITHM` | No | `HS256` | JWT signing algorithm. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `720` (`240` recommended in prod) | Token lifetime in minutes. |
| `CORS_ORIGINS` | **Yes** (no `*`) | `http://localhost:5173,...` | Comma-separated allowed browser origins. |
| `DATABASE_URL` | **Yes** (PostgreSQL) | `sqlite:///./twinx.db` | SQLAlchemy connection string (`postgresql+psycopg2://...`). |
| `ADMIN_EMAIL` | Recommended (first boot) | `""` | Email for idempotent production admin bootstrap (independent of `SEED_DEMO_DATA`). |
| `ADMIN_PASSWORD` | Recommended (first boot) | `""` | Bcrypt-hashed initial admin password (`>= 8` chars, `<= 72` bytes). Never overwrites existing accounts or logs secrets. |
| `ADMIN_FULL_NAME` | No | `TWINX System Admin` | Display name for the bootstrapped admin account. |
| `SEED_DEMO_DATA` | No | `true` (`false` in prod) | Seeds demo equipment, ECUs, test suite, and (if passwords set) users. |
| `DEFAULT_ADMIN_EMAIL` | Only if seeding | `admin@twinx.io` | Initial admin email when `SEED_DEMO_DATA=true`. |
| `DEFAULT_ADMIN_PASSWORD` | Only if seeding in prod | `""` | Must be set explicitly via env when seeding in production. |
| `DEFAULT_ENGINEER_EMAIL` | Only if seeding | `engineer@twinx.io` | Initial engineer email when `SEED_DEMO_DATA=true`. |
| `DEFAULT_ENGINEER_PASSWORD` | Only if seeding in prod | `""` | Must be set explicitly via env when seeding in production. |
| `SIMULATION_DEFAULT_INTERVAL_SEC` | No | `1.0` | Background digital twin tick interval (seconds, min `0.5`). |
| `TELEMETRY_RETENTION_ROWS_PER_EQUIPMENT` | No | `5000` | Max retained telemetry rows per twin before pruning. |
| `CAN_HISTORY_MAX_ROWS` | No | `2000` | Max retained CAN frames before pruning. |
| `CAN_INTERFACE` | No | `virtual` | Uses `python-can` virtual bus if installed, else internal bus. |
| `CAN_CHANNEL` | No | `twinx_vcan0` | Virtual CAN channel label. |
| `RATE_LIMIT_REQUESTS_PER_MINUTE` | No | `300` (`180` recommended in prod) | Per-IP sliding-window request limit. |

## Frontend Variables (Vite Build-Time)

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `VITE_API_BASE_URL` | When split-hosted | `/api` | Backend REST API root (e.g. `https://twinx-api.onrender.com/api`). Leave empty when proxied by Nginx. |
| `VITE_WS_URL` | When split-hosted | Auto (`ws(s)://<host>/ws/telemetry`) | Backend WebSocket endpoint (`wss://twinx-api.onrender.com/ws/telemetry`). |

## Generating Secrets Securely
```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```
Never store generated secrets inside Git-tracked files (`.env`, `.env.local`, and `*.db` are excluded via `.gitignore`).
