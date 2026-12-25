"""Comprehensive automated tests & audit verification suite for TWINX backend."""

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

# Use isolated test SQLite database & explicit test credentials (never hardcoded in prod config)
TEST_DB = BACKEND_DIR / "test_twinx.db"
if TEST_DB.exists():
    TEST_DB.unlink()
TEST_ADMIN_PW = "TestAdmin#2026!"
TEST_ENG_PW = "TestEng#2026!"

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["SEED_DEMO_DATA"] = "true"
os.environ["DEFAULT_ADMIN_PASSWORD"] = TEST_ADMIN_PW
os.environ["DEFAULT_ENGINEER_PASSWORD"] = TEST_ENG_PW
os.environ["APP_ENV"] = "development"

from app.core.config import Settings, get_settings  # noqa: E402
get_settings.cache_clear()

from app.main import app  # noqa: E402
from app.can.simulator import can_simulator  # noqa: E402
from app.simulation.engine import twin_engine  # noqa: E402
from app.simulation.profiles import get_profile  # noqa: E402
from app.simulation.sensor_simulator import SensorSimulator  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c
    if TEST_DB.exists():
        try:
            TEST_DB.unlink()
        except OSError:
            pass


def _auth_header(client: TestClient, email: str, password: str):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _admin_headers(client: TestClient):
    return _auth_header(client, "admin@twinx.io", TEST_ADMIN_PW)


def _eng_headers(client: TestClient):
    return _auth_header(client, "engineer@twinx.io", TEST_ENG_PW)


def test_health_and_root(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"
    root = client.get("/")
    assert root.status_code == 200
    assert root.json()["simulation_only"] is True


def test_production_security_guard():
    bad_prod = Settings(APP_ENV="production", SECRET_KEY="twinx-dev-secret-key-change-in-production-9f8e7d6c5b4a")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        bad_prod.validate_runtime_security()

    bad_cors = Settings(
        APP_ENV="production",
        SECRET_KEY="a" * 40,
        SEED_DEMO_DATA=False,
        CORS_ORIGINS="*",
    )
    with pytest.raises(RuntimeError, match="CORS_ORIGINS"):
        bad_cors.validate_runtime_security()

    bad_partial_admin = Settings(
        APP_ENV="production",
        SECRET_KEY="a" * 40,
        SEED_DEMO_DATA=False,
        CORS_ORIGINS="https://twinx.example.com",
        ADMIN_EMAIL="admin@twinx.io",
        ADMIN_PASSWORD="",
    )
    with pytest.raises(RuntimeError, match="ADMIN_EMAIL"):
        bad_partial_admin.validate_runtime_security()

    bad_placeholder_admin = Settings(
        APP_ENV="production",
        SECRET_KEY="a" * 40,
        SEED_DEMO_DATA=False,
        CORS_ORIGINS="https://twinx.example.com",
        ADMIN_EMAIL="admin@twinx.io",
        ADMIN_PASSWORD="REPLACE_WITH_PASSWORD",
    )
    with pytest.raises(RuntimeError, match="ADMIN_PASSWORD"):
        bad_placeholder_admin.validate_runtime_security()


def test_admin_bootstrap_lifecycle_and_no_overwrite(client, caplog):
    from app.core.database import SessionLocal
    from app.models.entities import User
    from app.services.bootstrap import bootstrap_admin_user

    db = SessionLocal()
    try:
        # 1. Skips when unconfigured
        res_skip = bootstrap_admin_user(db, email="", password="")
        assert res_skip["action"] == "skipped"

        # 2. Rejects placeholder / short passwords
        assert bootstrap_admin_user(db, email="boot-admin@twinx.io", password="CHANGE_ME_12345")["reason"] == "placeholder_password"
        assert bootstrap_admin_user(db, email="boot-admin@twinx.io", password="short")["reason"] == "password_too_short"

        # 3. Creates admin user with bcrypt hash
        init_pw = "BootAdmin#2026!"
        res_create = bootstrap_admin_user(db, email="  Boot-Admin@Twinx.io  ", password=init_pw)
        assert res_create == {"action": "created", "role": "admin"}

        user = db.query(User).filter(User.email == "boot-admin@twinx.io").first()
        assert user is not None
        assert user.role == "admin"
        assert user.is_active is True
        assert user.hashed_password.startswith("$2")
        assert init_pw not in user.hashed_password
        assert init_pw not in caplog.text

        # 4. Login returns JWT and passes admin-only RBAC
        login_res = client.post("/api/auth/login", json={"email": "boot-admin@twinx.io", "password": init_pw})
        assert login_res.status_code == 200
        assert init_pw not in login_res.text
        assert "hashed_password" not in login_res.text
        assert login_res.json()["user"]["role"] == "admin"
        boot_headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}
        assert client.get("/api/audit-logs", headers=boot_headers).status_code == 200

        # 5. Re-running bootstrap with a DIFFERENT password MUST NOT overwrite existing password
        alt_pw = "DifferentPw#2026!"
        res_exists = bootstrap_admin_user(db, email="boot-admin@twinx.io", password=alt_pw)
        assert res_exists == {"action": "exists", "role": "admin"}
        assert client.post("/api/auth/login", json={"email": "boot-admin@twinx.io", "password": init_pw}).status_code == 200
        assert client.post("/api/auth/login", json={"email": "boot-admin@twinx.io", "password": alt_pw}).status_code == 401

        # 6. Refuses to escalate or overwrite existing non-admin account
        reg = client.post("/api/auth/register", json={
            "email": "existing-eng@twinx.io",
            "full_name": "Existing Engineer",
            "password": "EngPassword!2026",
            "role": "engineer",
        })
        assert reg.status_code == 201
        conflict = bootstrap_admin_user(db, email="existing-eng@twinx.io", password="NewAdminPassword!2026")
        assert conflict == {"action": "conflict_non_admin", "role": "engineer"}
        still_eng = db.query(User).filter(User.email == "existing-eng@twinx.io").first()
        assert still_eng.role == "engineer"
        assert client.post("/api/auth/login", json={"email": "existing-eng@twinx.io", "password": "EngPassword!2026"}).status_code == 200
    finally:
        db.close()


def test_auth_register_login_me_and_role_escalation_blocked(client):
    # Admin self-registration must be rejected at schema validation layer
    esc = client.post("/api/auth/register", json={
        "email": "hacker@twinx.io",
        "full_name": "Bad Actor",
        "password": "StrongPassword!123",
        "role": "admin",
    })
    assert esc.status_code == 422

    reg = client.post("/api/auth/register", json={
        "email": "tester@twinx.io",
        "full_name": "QA Engineer",
        "password": "StrongPassword!123",
        "role": "engineer",
    })
    assert reg.status_code == 201, reg.text
    token = reg.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "tester@twinx.io"

    bad = client.post("/api/auth/login", json={"email": "tester@twinx.io", "password": "wrong"})
    assert bad.status_code == 401


def test_unauthenticated_and_rbac_enforcement(client):
    # All mutating / sensitive routes must reject anonymous calls
    assert client.post("/api/simulation/pause", json={}).status_code == 401
    assert client.post("/api/faults/inject", json={"equipment_id": 1, "fault_type": "high_temperature"}).status_code == 401
    assert client.post("/api/can/send", json={"arbitration_id": 0x100}).status_code == 401
    assert client.post("/api/ecu/1/clear-dtc").status_code == 401
    assert client.post("/api/ecu/1/uds", json={"service_id": "0x3E"}).status_code == 401
    assert client.post("/api/tests/execute", json={"suite_id": 1}).status_code == 401
    assert client.post("/api/maintenance/recommend", json={"equipment_id": 1}).status_code == 401
    assert client.get("/api/audit-logs").status_code == 401

    # Viewer cannot mutate or access admin audit logs
    v_reg = client.post("/api/auth/register", json={
        "email": "viewer@twinx.io",
        "full_name": "Readonly Viewer",
        "password": "ViewerPassword!123",
        "role": "viewer",
    })
    assert v_reg.status_code == 201
    v_headers = {"Authorization": f"Bearer {v_reg.json()['access_token']}"}
    assert client.post("/api/simulation/pause", json={}, headers=v_headers).status_code == 403
    assert client.post("/api/faults/inject", json={"equipment_id": 1, "fault_type": "high_temperature"}, headers=v_headers).status_code == 403
    assert client.get("/api/audit-logs", headers=v_headers).status_code == 403

    # Engineer cannot access admin-only audit logs
    eng_h = _eng_headers(client)
    assert client.get("/api/audit-logs", headers=eng_h).status_code == 403

    # Admin can access audit logs
    admin_h = _admin_headers(client)
    assert client.get("/api/audit-logs", headers=admin_h).status_code == 200


def test_equipment_list_and_crud(client):
    admin_h = _admin_headers(client)
    eng_h = _eng_headers(client)
    res = client.get("/api/equipment")
    assert res.status_code == 200
    assert len(res.json()) >= 4

    created = client.post("/api/equipment", headers=eng_h, json={
        "equipment_code": "MTR-TEST-99",
        "name": "Test Motor Unit",
        "equipment_type": "industrial_motor",
        "description": "Created by pytest",
        "sampling_interval_sec": 1.0,
    })
    assert created.status_code == 201, created.text
    eq_id = created.json()["id"]

    upd = client.put(f"/api/equipment/{eq_id}", headers=eng_h, json={"name": "Test Motor Renamed"})
    assert upd.status_code == 200
    assert upd.json()["name"] == "Test Motor Renamed"

    # Engineer cannot delete equipment (admin only)
    assert client.delete(f"/api/equipment/{eq_id}", headers=eng_h).status_code == 403
    # Admin can delete
    assert client.delete(f"/api/equipment/{eq_id}", headers=admin_h).status_code == 204


def test_sensor_simulator_physics_and_faults():
    profile = get_profile("automotive_ecu")
    sim = SensorSimulator(seed=7)
    normal = sim.generate(1, "automotive_ecu", profile, mode="normal")
    assert normal["sensor_status"] == "ok"
    assert normal["temperature"] is not None
    assert 10.0 < normal["voltage"] < 16.0

    low_v = sim.generate(1, "automotive_ecu", profile, mode="fault", active_faults=[{"fault_type": "low_voltage", "severity": 0.95}])
    assert low_v["voltage"] <= profile["limits"]["voltage"]["crit_low"]

    disc = sim.generate(1, "automotive_ecu", profile, mode="fault", active_faults=[{"fault_type": "sensor_disconnect", "severity": 1.0}])
    assert disc["temperature"] is None
    assert disc["sensor_status"] == "disconnected"


def test_can_dbc_roundtrip_validation_and_bus_off_isolation(client):
    eng_h = _eng_headers(client)
    encoded = can_simulator.dbc.encode(0x100, {
        "EngineRPM": 3100.0,
        "CoolantTemp": 92.0,
        "ThrottlePos": 48.0,
        "OilPressure": 4.6,
        "EngineLoad": 60.0,
        "FaultFlags": 1.0,
    })
    decoded = can_simulator.dbc.decode(0x100, encoded)
    assert abs(decoded["EngineRPM"] - 3100.0) < 1.0
    assert abs(decoded["CoolantTemp"] - 92.0) < 1.5

    send_res = client.post("/api/can/send", headers=eng_h, json={
        "arbitration_id": 0x100,
        "signals": {"EngineRPM": 2400, "CoolantTemp": 88, "ThrottlePos": 30, "OilPressure": 4.2, "EngineLoad": 40, "FaultFlags": 0},
        "source_node": "TESTER",
    })
    assert send_res.status_code == 200
    assert send_res.json()["decoded_signals"]["EngineRPM"] == 2400.0

    # Invalid odd-length hex and >DLC payload must return 400
    bad_odd = client.post("/api/can/send", headers=eng_h, json={"arbitration_id": 0x100, "data_hex": "ABC"})
    assert bad_odd.status_code == 400
    bad_len = client.post("/api/can/send", headers=eng_h, json={"arbitration_id": 0x100, "dlc": 4, "data_hex": "010203040506"})
    assert bad_len.status_code == 400

    # Test per-equipment bus-off isolation
    can_simulator.set_bus_off(True, "ECU-ENG-001")
    can_simulator.set_bus_off(False, "BMS-EV-001")
    st = client.get("/api/can/status").json()
    assert st["hardware_connected"] is False
    assert st["is_bus_off"] is True
    assert "ECU-ENG-001" in st["bus_off_sources"]
    can_simulator.set_bus_off(False, "ECU-ENG-001")


def test_simulation_controls_and_all_7_scenarios(client):
    eng_h = _eng_headers(client)
    res = client.get("/api/simulation/status")
    assert res.status_code == 200
    assert len(res.json()) >= 4

    eq_id = res.json()[0]["equipment_id"]
    assert client.post("/api/simulation/pause", headers=eng_h, json={"equipment_id": eq_id}).status_code == 200
    assert client.post("/api/simulation/resume", headers=eng_h, json={"equipment_id": eq_id, "speed": 2.0}).status_code == 200

    scens = client.get("/api/simulation/scenarios").json()
    assert len(scens) == 7
    for sc in scens:
        trig = client.post("/api/simulation/scenarios/trigger", headers=eng_h, json={"scenario_id": sc["id"]})
        assert trig.status_code == 200, f"Scenario {sc['id']} failed: {trig.text}"
        if sc["fault_type"]:
            assert trig.json()["latest_state"]["is_anomaly"] is True

    # Reset all after scenario sweep
    assert client.post("/api/faults/reset", headers=eng_h, json={}).status_code == 200


def test_fault_injection_dtc_ai_maintenance_flow(client):
    eng_h = _eng_headers(client)
    eqs = client.get("/api/equipment").json()
    motor = next(e for e in eqs if e["equipment_type"] == "industrial_motor")

    inj = client.post("/api/faults/inject", headers=eng_h, json={
        "equipment_id": motor["id"],
        "fault_type": "excessive_vibration",
        "severity": 0.95,
    })
    assert inj.status_code == 200, inj.text
    assert inj.json()["simulation_update"]["is_anomaly"] is True

    # AI metrics reflect leak-free disjoint simulation runs
    m = client.get("/api/ai/model-metrics").json()
    assert m["models_loaded"] is True
    assert m["split_strategy"] == "disjoint_simulation_runs"
    assert m["dataset_rows"] == 5760

    det = client.post("/api/ai/detect", headers=eng_h, json={
        "equipment_id": motor["id"],
        "temperature": 62.0,
        "vibration": 9.8,
        "voltage": 414.0,
        "current": 44.0,
        "rpm": 1480.0,
        "pressure": 7.4,
        "speed": 0.0,
        "battery_soc": 100.0,
    })
    assert det.status_code == 200
    assert det.json()["is_anomaly"] is True
    assert det.json()["predicted_fault_category"] == "excessive_vibration"

    # Trigger repeated maintenance recommendations and verify pending_maintenance is deduplicated per equipment
    client.post("/api/maintenance/recommend", headers=eng_h, json={"equipment_id": motor["id"]})
    client.post("/api/maintenance/recommend", headers=eng_h, json={"equipment_id": motor["id"]})
    ov = client.get("/api/overview").json()
    assert ov["kpis"]["pending_maintenance"] <= ov["kpis"]["total_equipment"]

    rst = client.post("/api/faults/reset", headers=eng_h, json={"equipment_id": motor["id"]})
    assert rst.status_code == 200


def test_ecu_uds_and_clear_dtc(client):
    eng_h = _eng_headers(client)
    ecus = client.get("/api/ecu").json()
    assert len(ecus) == 3
    ecu = next(e for e in ecus if e["ecu_type"] == "ECU")

    uds_10 = client.post(f"/api/ecu/{ecu['id']}/uds", headers=eng_h, json={"service_id": "0x10", "sub_function": "0x03"})
    assert uds_10.status_code == 200
    assert uds_10.json()["response_sid"] == "0x50"

    uds_3e = client.post(f"/api/ecu/{ecu['id']}/uds", headers=eng_h, json={"service_id": "0x3E"})
    assert uds_3e.status_code == 200
    assert uds_3e.json()["response_sid"] == "0x7E"

    uds_unsupported = client.post(f"/api/ecu/{ecu['id']}/uds", headers=eng_h, json={"service_id": "0x27"})
    assert uds_unsupported.status_code == 200
    assert uds_unsupported.json()["response_sid"] == "0x7F"
    assert uds_unsupported.json()["nrc"] == "0x11"

    assert client.post(f"/api/ecu/{ecu['id']}/clear-dtc", headers=eng_h).status_code == 200


def test_automated_ecu_testing_suite(client):
    eng_h = _eng_headers(client)
    suites = client.get("/api/tests").json()
    assert len(suites) >= 1
    assert len(suites[0]["test_cases"]) == 10

    ecus = client.get("/api/ecu").json()
    ecu = next(e for e in ecus if e["ecu_type"] == "ECU")

    exec_res = client.post("/api/tests/execute", headers=eng_h, json={"suite_id": suites[0]["id"], "ecu_id": ecu["id"]})
    assert exec_res.status_code == 200, exec_res.text
    results = exec_res.json()
    assert len(results) == 10
    failed = {r["test_code"]: r["status"] for r in results if r["status"] != "PASS"}
    assert not failed, f"Automated ECU tests failed: {failed}"


def test_reports_pdf_and_csv_export(client):
    for rtype in ("health", "diagnostics", "anomaly", "maintenance", "tests"):
        r_pdf = client.get(f"/api/reports/export?report_type={rtype}&format=pdf")
        assert r_pdf.status_code == 200
        assert r_pdf.headers["content-type"] == "application/pdf"
        assert r_pdf.content.startswith(b"%PDF")

        r_csv = client.get(f"/api/reports/export?report_type={rtype}&format=csv")
        assert r_csv.status_code == 200
        assert "text/csv" in r_csv.headers["content-type"]
        assert len(r_csv.content) > 20


def test_websocket_connection_and_token_validation(client):
    login_res = client.post("/api/auth/login", json={"email": "engineer@twinx.io", "password": TEST_ENG_PW})
    token = login_res.json()["access_token"]
    with client.websocket_connect(f"/ws/telemetry?token={token}") as ws:
        msg = ws.receive_json()
        assert msg["type"] == "connected"

    # Invalid token must be rejected
    with pytest.raises(Exception):
        with client.websocket_connect("/ws/telemetry?token=invalid.jwt.token") as ws:
            ws.receive_json()


def test_concurrent_simulation_tick_safety():
    # Smoke check background engine lock & direct step_all_running
    res = twin_engine.step_all_running()
    assert res is None or res["type"] == "telemetry_batch"


def test_cors_origin_parsing_robustness():
    s = Settings(CORS_ORIGINS="  https://twinx-digital-twin-platform.vercel.app/ , https://custom.example.com/ ,  ")
    origins = s.cors_origins_list
    assert "https://twinx-digital-twin-platform.vercel.app" in origins
    assert "https://custom.example.com" in origins
    assert "http://localhost:5173" in origins
    assert all(not o.endswith("/") for o in origins)
    assert "*" not in origins


def test_cors_preflight_and_post_login_headers(client):
    vercel_origin = "https://twinx-digital-twin-platform.vercel.app"

    # OPTIONS preflight for /api/auth/login
    preflight = client.options(
        "/api/auth/login",
        headers={
            "Origin": vercel_origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type, Authorization",
        },
    )
    assert preflight.status_code == 200, preflight.text
    assert preflight.headers.get("access-control-allow-origin") == vercel_origin
    assert preflight.headers.get("access-control-allow-credentials") == "true"
    allow_methods = preflight.headers.get("access-control-allow-methods", "")
    assert "POST" in allow_methods.upper()
    allow_headers = preflight.headers.get("access-control-allow-headers", "").lower()
    assert "content-type" in allow_headers
    assert "authorization" in allow_headers

    # Actual POST /api/auth/login must also include CORS headers (even on 401 invalid credentials)
    post_res = client.post(
        "/api/auth/login",
        headers={"Origin": vercel_origin},
        json={"email": "admin@twinx.io", "password": TEST_ADMIN_PW},
    )
    assert post_res.status_code == 200, post_res.text
    assert post_res.headers.get("access-control-allow-origin") == vercel_origin
    assert post_res.headers.get("access-control-allow-credentials") == "true"

    # Error response (401) must also preserve CORS headers so browser can read JSON error
    err_res = client.post(
        "/api/auth/login",
        headers={"Origin": vercel_origin},
        json={"email": "admin@twinx.io", "password": "wrong-password"},
    )
    assert err_res.status_code == 401
    assert err_res.headers.get("access-control-allow-origin") == vercel_origin

    # Disallowed origin must NOT receive Access-Control-Allow-Origin
    bad_preflight = client.options(
        "/api/auth/login",
        headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert bad_preflight.status_code == 400
    assert "access-control-allow-origin" not in bad_preflight.headers
