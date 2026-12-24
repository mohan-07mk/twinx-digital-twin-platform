# TWINX Deployment Troubleshooting

## 1. Backend Fails Immediately on Startup with `RuntimeError: SECRET_KEY`
- **Cause:** `APP_ENV=production` is set while `SECRET_KEY` is missing, shorter than 32 chars, or still contains the dev placeholder.
- **Fix:** Generate a fresh secret (`python -c "import secrets; print(secrets.token_urlsafe(48))"`) and set `SECRET_KEY` in your host environment or `.env`.

## 2. Backend Fails with `RuntimeError: Wildcard CORS_ORIGINS`
- **Cause:** `CORS_ORIGINS=*` is rejected in production mode.
- **Fix:** Set explicit comma-separated origins, e.g. `CORS_ORIGINS=https://twinx.vercel.app`.

## 3. WebSocket Badge Shows `SYNC` Instead of `WS LIVE`
- **Cause 1:** Frontend served over `https://` trying to open `ws://` (mixed content blocked).
  - **Fix:** Set `VITE_WS_URL=wss://<your-backend-host>/ws/telemetry` and rebuild frontend.
- **Cause 2:** Reverse proxy does not forward WebSocket Upgrade headers.
  - **Fix:** Confirm proxy passes `Upgrade` and `Connection "Upgrade"` headers (already configured in `docker/nginx.conf`).
- **Cause 3:** Expired/missing JWT in production mode (`WS_1008_POLICY_VIOLATION`).
  - **Fix:** Sign out and sign in again to obtain a fresh JWT token.

## 4. `alembic upgrade head` Fails to Connect to PostgreSQL
- Verify `DATABASE_URL` uses the `postgresql+psycopg2://` driver prefix (not legacy `postgres://`).
- For Supabase/managed Postgres, append `?sslmode=require` if TLS is enforced.

## 5. `401 Unauthorized` on Simulation, Fault Injection, or ECU Controls
- This is expected after security hardening. Ensure the client sends `Authorization: Bearer <JWT>` from `/api/auth/login` or `/api/auth/register`.
- `viewer` accounts receive `403 Forbidden` on mutating routes; use an `engineer` or `admin` account.

## 6. Multiple Workers Causing Duplicate Simulation Ticks
- Run the backend with `--workers 1` (configured in `docker-compose.prod.yml` and `render.yaml`) because the background digital twin loop runs in-process.
- For multi-worker scaling, decouple the simulation loop into a standalone worker service.

## 7. `CAN_STATUS` Reports `virtual_internal` / `pure_python_fallback`
- This is normal when optional packages are not installed. To enable `python-can` virtual bus and `cantools` DBC parsing, install `backend/requirements-can.txt`. Physical hardware is never implied in either mode.
