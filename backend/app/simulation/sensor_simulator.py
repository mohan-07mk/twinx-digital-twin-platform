import math
import random
from typing import Any, Dict, List, Optional


SENSOR_KEYS = [
    "temperature",
    "vibration",
    "voltage",
    "current",
    "rpm",
    "pressure",
    "speed",
    "battery_soc",
]


class SensorSimulator:
    """Physics-inspired sensor telemetry generator for digital twin equipment.

    Maintains per-equipment continuous state (phase, degradation drift, thermal inertia)
    so successive readings evolve smoothly rather than jumping randomly.
    """

    def __init__(self, seed: Optional[int] = None) -> None:
        self._rng = random.Random(seed)
        self._state: Dict[int, Dict[str, float]] = {}

    def reset_equipment(self, equipment_id: int, nominal: Dict[str, float]) -> None:
        self._state[equipment_id] = {
            "phase": self._rng.uniform(0.0, math.pi * 2),
            "degradation": 0.0,
            "thermal_bias": 0.0,
            "last_temperature": float(nominal.get("temperature", 45.0)),
            "last_soc": float(nominal.get("battery_soc", 85.0)),
        }

    def generate(
        self,
        equipment_id: int,
        equipment_type: str,
        profile: Dict[str, Any],
        mode: str = "normal",
        speed: float = 1.0,
        active_faults: Optional[List[Dict[str, Any]]] = None,
        tick: int = 0,
    ) -> Dict[str, Any]:
        nominal = profile["nominal"]
        noise = profile["noise"]
        limits = profile["limits"]

        if equipment_id not in self._state:
            self.reset_equipment(equipment_id, nominal)

        st = self._state[equipment_id]
        st["phase"] += 0.14 * max(0.5, min(speed, 4.0))
        phase = st["phase"]

        active_faults = active_faults or []
        fault_map = {f["fault_type"]: float(f.get("severity", 0.85)) for f in active_faults}

        # Duty cycle load wave (smooth sinusoidal demand + slight harmonic)
        duty = 0.5 + 0.35 * math.sin(phase) + 0.15 * math.sin(phase * 2.3)

        # Base correlated signals
        rpm_nom = float(nominal.get("rpm", 0.0))
        speed_nom = float(nominal.get("speed", 0.0))
        curr_nom = float(nominal.get("current", 20.0))
        volt_nom = float(nominal.get("voltage", 12.0))
        press_nom = float(nominal.get("pressure", 5.0))
        vib_nom = float(nominal.get("vibration", 1.5))

        if equipment_type == "industrial_elevator":
            # Periodic floor travel cycle
            moving = 0.2 + 0.8 * max(0.0, math.sin(phase * 0.7))
            rpm = rpm_nom * (0.35 + 0.75 * moving)
            spd = speed_nom * moving
            current = curr_nom * (0.45 + 0.75 * moving)
            pressure = press_nom + 0.45 * math.sin(phase * 0.5)
            voltage = volt_nom - 0.08 * (current - curr_nom)
        elif equipment_type == "industrial_motor":
            load = 0.75 + 0.3 * duty
            rpm = rpm_nom * (0.94 + 0.08 * duty)
            spd = 0.0
            current = curr_nom * load
            pressure = press_nom * (0.92 + 0.12 * load)
            voltage = volt_nom - 0.05 * (current - curr_nom)
        elif equipment_type == "automotive_ecu":
            rpm = rpm_nom * (0.65 + 0.55 * duty)
            spd = speed_nom * (0.55 + 0.6 * duty)
            current = curr_nom * (0.8 + 0.35 * duty)
            pressure = press_nom * (0.85 + 0.25 * (rpm / max(rpm_nom, 1.0)))
            voltage = volt_nom + 0.12 * math.sin(phase * 0.4)
        else:  # automotive_bms
            spd = speed_nom * (0.5 + 0.65 * duty)
            current = curr_nom * (0.4 + 0.9 * duty)
            rpm = 0.0
            pressure = press_nom + 0.04 * duty
            voltage = volt_nom - 0.09 * (current - curr_nom)

        # Thermal inertia toward equilibrium proportional to current
        temp_target = float(nominal.get("temperature", 45.0)) + 0.12 * (current - curr_nom)
        last_temp = st["last_temperature"]
        temperature = last_temp + 0.18 * (temp_target - last_temp)

        vibration = vib_nom * (0.85 + 0.25 * duty)

        # Gradual SOC behavior for EV/backup systems
        soc = st["last_soc"]
        if equipment_type == "automotive_bms":
            soc -= 0.015 * max(0.2, current / max(curr_nom, 1.0)) * min(speed, 4.0)
            if soc < 18.0:
                soc = 92.0  # simulated recharge cycle wrap
        else:
            soc = float(nominal.get("battery_soc", 90.0)) + 0.4 * math.sin(phase * 0.2)

        # Warning mode gentle drift
        if mode == "warning" and not fault_map:
            temperature += 0.18 * float(limits["temperature"]["warn"] - nominal["temperature"]) * 3.5
            vibration += 0.55 * (limits["vibration"]["warn"] - vib_nom)
            current += 0.45 * (limits["current"]["warn"] - curr_nom)

        # Gradual degradation accumulation
        if "performance_degradation" in fault_map:
            sev = fault_map["performance_degradation"]
            st["degradation"] = min(1.0, st["degradation"] + 0.04 * sev)
            d = st["degradation"]
            temperature += d * 0.35 * (limits["temperature"]["crit"] - nominal["temperature"]) * 2.5
            vibration += d * 1.1 * (limits["vibration"]["crit"] - vib_nom)
            current += d * 0.85 * (limits["current"]["warn"] - curr_nom)
            pressure -= d * 0.25 * press_nom
            voltage -= d * 0.07 * volt_nom
        else:
            st["degradation"] = max(0.0, st["degradation"] - 0.05)

        # Controlled Gaussian noise
        def noisy(val: float, key: str) -> float:
            sigma = float(noise.get(key, 0.0))
            return val + self._rng.gauss(0.0, sigma)

        temperature = noisy(temperature, "temperature")
        vibration = max(0.0, noisy(vibration, "vibration"))
        voltage = noisy(voltage, "voltage")
        current = noisy(current, "current")
        rpm = max(0.0, noisy(rpm, "rpm"))
        pressure = max(0.0, noisy(pressure, "pressure"))
        spd = max(0.0, noisy(spd, "speed"))
        soc = max(0.0, min(100.0, noisy(soc, "battery_soc")))

        # Inject explicit fault signatures
        sensor_status = "ok"

        if "high_temperature" in fault_map:
            sev = fault_map["high_temperature"]
            target_hi = limits["temperature"]["crit"] + 6.0 * sev
            temperature = max(temperature, last_temp + 3.2 * sev)
            temperature = min(target_hi + 8.0, temperature + self._rng.uniform(0.5, 2.5) * sev)
            if temperature > limits["temperature"]["warn"]:
                current += 0.18 * curr_nom * sev
            sensor_status = "degraded"

        if "excessive_vibration" in fault_map:
            sev = fault_map["excessive_vibration"]
            spike = self._rng.uniform(0.2, 2.4) if tick % 2 == 0 else self._rng.uniform(-0.2, 1.0)
            vibration = limits["vibration"]["crit"] * (0.85 + 0.35 * sev) + spike * sev
            temperature += 4.5 * sev
            sensor_status = "degraded"

        if "low_voltage" in fault_map:
            sev = fault_map["low_voltage"]
            crit_low = float(limits["voltage"].get("crit_low", volt_nom * 0.85))
            voltage = crit_low - self._rng.uniform(0.2, 0.8) * sev * (0.12 * volt_nom)
            sensor_status = "degraded"

        if "high_current" in fault_map:
            sev = fault_map["high_current"]
            current = limits["current"]["crit"] * (0.95 + 0.18 * sev) + self._rng.uniform(1.0, 5.0)
            temperature += 10.0 * sev
            voltage -= 0.05 * volt_nom * sev
            sensor_status = "degraded"

        if "abnormal_rpm" in fault_map:
            sev = fault_map["abnormal_rpm"]
            if rpm_nom > 100.0:
                rpm = limits["rpm"]["crit"] * (0.98 + 0.12 * sev) + self._rng.uniform(-120, 200)
            else:
                rpm = 650.0 + self._rng.uniform(150.0, 420.0) * sev
            vibration += 2.6 * sev
            sensor_status = "degraded"

        if "can_comm_failure" in fault_map or "ecu_timeout" in fault_map:
            sensor_status = "degraded"

        # Save thermal/SOC continuity before disconnection override
        st["last_temperature"] = max(0.0, min(160.0, temperature))
        st["last_soc"] = soc

        if "sensor_disconnect" in fault_map:
            sensor_status = "disconnected"
            # Simulated open-circuit / high-rail fault signature (e.g., P0113 IAT high)
            values = {
                "temperature": None,
                "vibration": round(vibration, 2),
                "voltage": round(voltage, 2),
                "current": round(current, 2),
                "rpm": round(rpm, 1),
                "pressure": round(pressure, 2),
                "speed": round(spd, 2),
                "battery_soc": round(soc, 2),
                "sensor_status": sensor_status,
            }
            return values

        return {
            "temperature": round(temperature, 2),
            "vibration": round(vibration, 2),
            "voltage": round(voltage, 2),
            "current": round(current, 2),
            "rpm": round(rpm, 1),
            "pressure": round(pressure, 2),
            "speed": round(spd, 2),
            "battery_soc": round(soc, 2),
            "sensor_status": sensor_status,
        }
