"""Shared feature engineering for ML training and live backend inference.

Normalizes each raw sensor value against its equipment-specific profile
(nominal baseline and warning/critical limits) so a single model pair generalizes
cleanly across automotive ECUs (12V), EV BMS (392V), elevators (400V), and motors (415V).
"""

from typing import Any, Dict, List

FEATURE_NAMES: List[str] = [
    "temp_norm",
    "vib_norm",
    "volt_norm",
    "curr_norm",
    "rpm_norm",
    "press_norm",
    "speed_norm",
    "soc_norm",
    "temp_ratio_warn",
    "vib_ratio_warn",
    "volt_low_margin",
    "curr_ratio_warn",
    "sensor_missing_flag",
]

FAULT_CLASSES: List[str] = [
    "normal",
    "high_temperature",
    "excessive_vibration",
    "low_voltage",
    "high_current",
    "abnormal_rpm",
    "sensor_malfunction",
    "equipment_degradation",
]


def extract_features(telemetry: Dict[str, Any], profile: Dict[str, Any]) -> List[float]:
    nominal = profile["nominal"]
    limits = profile["limits"]

    def _safe_val(key: str) -> tuple[float, bool]:
        v = telemetry.get(key)
        if v is None:
            return float(nominal.get(key, 0.0)), True
        return float(v), False

    temp, temp_missing = _safe_val("temperature")
    vib, vib_missing = _safe_val("vibration")
    volt, volt_missing = _safe_val("voltage")
    curr, curr_missing = _safe_val("current")
    rpm, _ = _safe_val("rpm")
    press, _ = _safe_val("pressure")
    spd, _ = _safe_val("speed")
    soc, _ = _safe_val("battery_soc")

    sensor_missing = 1.0 if (
        temp_missing or vib_missing or volt_missing or curr_missing
        or telemetry.get("sensor_status") == "disconnected"
    ) else 0.0

    # Relative deviation from nominal scaled by safe span
    def _norm(val: float, key: str, default_span: float = 10.0) -> float:
        nom = float(nominal.get(key, 0.0))
        lim = limits.get(key, {})
        hi = float(lim.get("crit", nom + default_span))
        span = max(abs(hi - nom), default_span * 0.25)
        return (val - nom) / span

    temp_norm = 4.5 if temp_missing else _norm(temp, "temperature", 25.0)
    vib_norm = _norm(vib, "vibration", 3.0)
    volt_norm = _norm(volt, "voltage", max(2.0, 0.1 * float(nominal.get("voltage", 12.0))))
    curr_norm = _norm(curr, "current", 20.0)
    rpm_norm = _norm(rpm, "rpm", 500.0)
    press_norm = _norm(press, "pressure", 2.0)
    speed_norm = _norm(spd, "speed", 15.0)
    soc_norm = (soc - float(nominal.get("battery_soc", 85.0))) / 30.0

    t_warn = float(limits["temperature"].get("warn", 80.0))
    v_warn = float(limits["vibration"].get("warn", 5.0))
    vl_nom = float(nominal.get("voltage", 12.0))
    vl_low = float(limits["voltage"].get("crit_low", vl_nom * 0.85))
    c_warn = float(limits["current"].get("warn", 50.0))

    temp_ratio_warn = 2.0 if temp_missing else temp / max(t_warn, 1.0)
    vib_ratio_warn = vib / max(v_warn, 0.5)
    volt_low_margin = (vl_nom - volt) / max(vl_nom - vl_low, 0.5)
    curr_ratio_warn = curr / max(c_warn, 1.0)

    return [
        round(temp_norm, 5),
        round(vib_norm, 5),
        round(volt_norm, 5),
        round(curr_norm, 5),
        round(rpm_norm, 5),
        round(press_norm, 5),
        round(speed_norm, 5),
        round(soc_norm, 5),
        round(temp_ratio_warn, 5),
        round(vib_ratio_warn, 5),
        round(volt_low_margin, 5),
        round(curr_ratio_warn, 5),
        sensor_missing,
    ]


def explain_abnormal_parameters(
    telemetry: Dict[str, Any], profile: Dict[str, Any]
) -> tuple[List[str], str]:
    limits = profile["limits"]
    issues: List[str] = []

    if telemetry.get("sensor_status") == "disconnected" or telemetry.get("temperature") is None:
        issues.append("temperature (sensor disconnected)")
    else:
        t = float(telemetry["temperature"])
        if t >= limits["temperature"]["warn"]:
            issues.append(f"temperature ({t:.1f}°C vs warn {limits['temperature']['warn']}°C)")

    if telemetry.get("vibration") is not None:
        v = float(telemetry["vibration"])
        if v >= limits["vibration"]["warn"]:
            issues.append(f"vibration ({v:.2f} mm/s vs warn {limits['vibration']['warn']} mm/s)")

    if telemetry.get("voltage") is not None:
        vl = float(telemetry["voltage"])
        wl = limits["voltage"].get("warn_low")
        wh = limits["voltage"].get("warn")
        if wl is not None and vl <= wl:
            issues.append(f"voltage low ({vl:.2f}V vs warn {wl}V)")
        elif wh is not None and vl >= wh:
            issues.append(f"voltage high ({vl:.2f}V vs warn {wh}V)")

    if telemetry.get("current") is not None:
        c = float(telemetry["current"])
        if c >= limits["current"]["warn"]:
            issues.append(f"current ({c:.1f}A vs warn {limits['current']['warn']}A)")

    if telemetry.get("rpm") is not None:
        r = float(telemetry["rpm"])
        if r >= limits["rpm"]["warn"]:
            issues.append(f"rpm ({r:.0f} RPM vs warn {limits['rpm']['warn']} RPM)")

    if issues:
        return issues, "Abnormal telemetry parameters: " + ", ".join(issues) + "."
    return [], "Telemetry pattern deviates modestly from nominal operating distribution."
