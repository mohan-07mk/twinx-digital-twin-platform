from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    ai,
    auth,
    can,
    ecu,
    equipment,
    faults,
    maintenance,
    reports,
    simulation,
    telemetry,
    testing,
    ws,
)
from app.api.deps import rate_limit_check
from app.core.config import get_settings
from app.core.database import SessionLocal, init_db
from app.core.logging import logger
from app.services.bootstrap import bootstrap_admin_user
from app.services.seed import seed_database
from app.simulation.engine import twin_engine

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.validate_runtime_security()
    logger.info("Starting %s v%s (env=%s)", settings.APP_NAME, settings.APP_VERSION, settings.APP_ENV)
    logger.info("CORS allowed origins: %s", settings.cors_origins_list)
    init_db()
    db = SessionLocal()
    try:
        bootstrap_admin_user(db)
        seed_database(db)
    finally:
        db.close()

    twin_engine.set_broadcaster(ws.ws_manager.broadcast)
    await twin_engine.start_background_loop()
    yield
    await twin_engine.stop_background_loop()
    logger.info("TWINX backend shutdown complete.")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Industry-grade software-simulated Digital Twin, Virtual ECU/CAN, "
        "AI Anomaly Detection & Predictive Maintenance Platform. "
        "Note: All vehicle/equipment interfaces are software simulations."
    ),
    lifespan=lifespan,
)

cors_origins = settings.cors_origins_list
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

prefix = settings.API_PREFIX
common_deps = [Depends(rate_limit_check)]

app.include_router(auth.router, prefix=prefix, dependencies=common_deps)
app.include_router(equipment.router, prefix=prefix, dependencies=common_deps)
app.include_router(simulation.router, prefix=prefix, dependencies=common_deps)
app.include_router(telemetry.router, prefix=prefix, dependencies=common_deps)
app.include_router(ecu.router, prefix=prefix, dependencies=common_deps)
app.include_router(can.router, prefix=prefix, dependencies=common_deps)
app.include_router(ai.router, prefix=prefix, dependencies=common_deps)
app.include_router(maintenance.router, prefix=prefix, dependencies=common_deps)
app.include_router(testing.router, prefix=prefix, dependencies=common_deps)
app.include_router(faults.router, prefix=prefix, dependencies=common_deps)
app.include_router(reports.router, prefix=prefix, dependencies=common_deps)
app.include_router(ws.router)


@app.get("/")
def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "operational",
        "docs": "/docs",
        "websocket": "/ws/telemetry",
        "simulation_only": True,
    }


@app.get("/health")
def health_check():
    return {"status": "healthy", "version": settings.APP_VERSION}
