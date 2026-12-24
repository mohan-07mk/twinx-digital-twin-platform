import json
from functools import lru_cache
from typing import Any, Dict, List

from app.core.config import get_settings


@lru_cache
def load_equipment_profiles() -> Dict[str, Any]:
    settings = get_settings()
    with open(settings.profiles_path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_profile(equipment_type: str) -> Dict[str, Any]:
    profiles = load_equipment_profiles()
    if equipment_type not in profiles:
        raise ValueError(f"Unknown equipment type: {equipment_type}")
    return profiles[equipment_type]


@lru_cache
def load_scenarios() -> List[Dict[str, Any]]:
    settings = get_settings()
    with open(settings.scenarios_path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_scenario(scenario_id: str) -> Dict[str, Any]:
    for s in load_scenarios():
        if s["id"] == scenario_id:
            return s
    raise ValueError(f"Unknown scenario: {scenario_id}")
