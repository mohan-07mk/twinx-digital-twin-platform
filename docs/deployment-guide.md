# TWINX Production Deployment Guide

This guide covers three verified deployment targets for **TWINX**:
1. **Docker Compose** (Self-hosted VPS / VM with Nginx + PostgreSQL 16)
2. **Managed Cloud Split** (**Vercel / Netlify** frontend + **Render** backend + **Supabase / Render** PostgreSQL)

> **Status Note:** Deployment configurations are statically prepared and validated locally. No live cloud host has been provisioned yet—replace placeholder domains and secrets with your own account credentials before deploying.

---

## Option A: Self-Hosted Docker Compose (Recommended for Single-Node Production)

### 1. Prepare Environment
```bash
cp .env.production.example .env
```
Edit `.env` and set:
- `SECRET_KEY` (generate via `python -c "import secrets; print(secrets.token_urlsafe(48))"`)
- `POSTGRES_PASSWORD` (strong random password)
- `CORS_ORIGINS=https://your-domain.com` (explicit origins only; `*` is blocked in production)
- `SEED_DEMO_DATA=false` (recommended in production; or supply explicit strong passwords)

### 2. Build & Launch
```bash
docker compose -f docker-compose.prod.yml up --build -d
```
The backend container automatically runs `alembic upgrade head` before starting `uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1`.

### 3. Verify Deployment
```bash
curl https://your-domain.com/api/health   # or http://localhost/api/health
docker compose -f docker-compose.prod.yml logs -f backend
```
Put a TLS reverse proxy (Caddy, Traefik, Cloudflare, or host Nginx + Certbot) in front of port `80` so traffic uses `https://` and `wss://`.

---

## Option B: Managed Cloud Deployment (Vercel/Netlify + Render + Supabase PostgreSQL)

### Step 1: Provision Hosted PostgreSQL (Supabase or Render Postgres)
1. Create a PostgreSQL 15/16 instance.
2. Copy the SQLAlchemy-compatible connection string (`postgresql+psycopg2://USER:PASS@HOST:5432/DBNAME?sslmode=require`).
3. Run the Alembic baseline migration once from your local shell or CI job:
   ```bash
   cd backend
   DATABASE_URL="postgresql+psycopg2://..." alembic upgrade head
   ```

### Step 2: Deploy FastAPI Backend on Render
1. Connect your GitHub repository in Render and select **Blueprint** (auto-detects `render.yaml`) or create a **Web Service**:
   - **Root Directory:** `.`
   - **Build Command:** `pip install -r backend/requirements.txt`
   - **Start Command:** `cd backend && alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1`
2. Configure environment variables (`APP_ENV=production`, `SECRET_KEY`, `DATABASE_URL`, `CORS_ORIGINS=https://<your-frontend>.vercel.app`, `SEED_DEMO_DATA=false`).
3. Verify `https://<your-backend>.onrender.com/health` returns `{"status":"healthy"}`.

*(Optional: Install `backend/requirements-can.txt` in the build command if you want `python-can` virtual bus and `cantools` DBC parsing instead of the pure-Python fallbacks.)*

### Step 3: Deploy React + Vite Frontend on Vercel or Netlify
1. Connect your GitHub repository and set:
   - **Root Directory:** `frontend`
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
2. Set build-time environment variables:
   - `VITE_API_BASE_URL=https://<your-backend>.onrender.com/api`
   - `VITE_WS_URL=wss://<your-backend>.onrender.com/ws/telemetry`
3. Deploy (SPA fallback rewrites are preconfigured in `frontend/vercel.json` and `frontend/netlify.toml`).
4. Update the backend `CORS_ORIGINS` variable to match your exact live frontend URL and redeploy backend.

---

## Post-Deployment Verification Checklist
- [ ] User registration & login return valid JWTs.
- [ ] Dashboard KPIs load from `/api/overview`.
- [ ] WebSocket badge shows `WS LIVE` over `wss://`.
- [ ] Digital Twin simulation controls & fault injection update telemetry and DTCs.
- [ ] Virtual ECU Lab (`0x10`, `0x19`, `0x22`, `0x3E`) & CAN Analyzer display live decoded frames.
- [ ] AI Diagnostics reports `models_loaded: true` with leak-free metrics.
- [ ] Automated Testing executes all 10 cases (`TC-001`–`TC-010`).
- [ ] PDF and CSV report downloads succeed.
