"""AI/ML Inference Service loading Joblib Isolation Forest & Random Forest models.

Falls back cleanly to the documented rule-based diagnostic engine if artifacts are absent.
"""

from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional

import joblib
import numpy as np

from app.ai.features import FEATURE_NAMES, explain_abnormal_parameters, extract_features
from app.core.config import get_settings
from app.core.logging import logger


class AIService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.scaler = None
        self.iso_forest = None
        self.rf_clf = None
        self.metrics: Optional[Dict[str, Any]] = None
        self.models_loaded = False
        self.load_models()

    def load_models(self) -> bool:
        models_dir = self.settings.ml_models_dir
        eval_file = self.settings.ml_eval_dir / "metrics.json"
        try:
            scaler_p = models_dir / "scaler.joblib"
            iso_p = models_dir / "isolation_forest.joblib"
            rf_p = models_dir / "random_forest_classifier.joblib"
            if scaler_p.exists() and iso_p.exists() and rf_p.exists():
                self.scaler = joblib.load(scaler_p)
                self.iso_forest = joblib.load(iso_p)
                self.rf_clf = joblib.load(rf_p)
                # Avoid thread-pool dispatch overhead on single-row real-time inference
                if hasattr(self.iso_forest, "n_jobs"):
                    self.iso_forest.n_jobs = 1
                if hasattr(self.rf_clf, "n_jobs"):
                    self.rf_clf.n_jobs = 1
                self.models_loaded = True
                logger.info("Loaded trained ML models (IsolationForest + RandomForest) from %s", models_dir)
            else:
                self.models_loaded = False
                logger.warning("ML model artifacts missing in %s; using rule-based fallback", models_dir)

            if eval_file.exists():
                with open(eval_file, "r", encoding="utf-8") as f:
                    self.metrics = json.load(f)
        except Exception as exc:
            self.models_loaded = False
            logger.error("Failed loading ML artifacts: %s", exc)
        return self.models_loaded

    def get_metrics(self) -> Dict[str, Any]:
        if self.metrics:
            return {"models_loaded": self.models_loaded, **self.metrics}
        return {
            "models_loaded": self.models_loaded,
            "message": "Models not yet trained. Run ml/training/train_models.py to generate real evaluation metrics.",
        }

    def predict(
        self,
        equipment_id: int,
        telemetry: Dict[str, Any],
        profile: Dict[str, Any],
    ) -> Dict[str, Any]:
        abnormal_params, explanation = explain_abnormal_parameters(telemetry, profile)
        now = datetime.now(timezone.utc).isoformat()

        if self.models_loaded and self.scaler is not None and self.iso_forest is not None and self.rf_clf is not None:
            feats = np.array([extract_features(telemetry, profile)], dtype=np.float64)
            feats_scaled = self.scaler.transform(feats)

            # Isolation Forest raw decision_function: negative => anomalous (matches predict() == -1)
            # Computing both decision_function() and predict() runs every tree twice; derive flag directly.
            decision = float(self.iso_forest.decision_function(feats_scaled)[0])
            iso_flag = decision < 0.0
            # Map decision function smoothly into [0, 1] anomaly score
            anomaly_score = float(np.clip(0.5 - decision * 1.9, 0.0, 1.0))

            probs = self.rf_clf.predict_proba(feats_scaled)[0]
            best_idx = int(np.argmax(probs))
            pred_class = str(self.rf_clf.classes_[best_idx])
            confidence = float(probs[best_idx])

            is_anomaly = bool(iso_flag or (pred_class != "normal" and confidence >= 0.55) or len(abnormal_params) > 0)
            if pred_class == "normal" and abnormal_params:
                is_anomaly = True
                # Preserve transparency without masking threshold breach
                explanation = f"{explanation} (IsolationForest score={anomaly_score:.2f})"

            if not is_anomaly:
                severity = "normal"
                pred_class = "normal"
                explanation = "All telemetry features fall within learned normal operating bounds."
            elif pred_class in ("sensor_malfunction", "low_voltage", "high_current") or anomaly_score >= 0.78 or len(abnormal_params) >= 2:
                severity = "critical"
            else:
                severity = "warning"

            return {
                "equipment_id": equipment_id,
                "is_anomaly": is_anomaly,
                "predicted_fault_category": pred_class,
                "anomaly_score": round(anomaly_score, 4),
                "confidence": round(confidence, 4),
                "severity": severity,
                "model_used": "IsolationForest + RandomForestClassifier",
                "explanation": explanation,
                "abnormal_parameters": abnormal_params,
                "sensor_snapshot": {k: telemetry.get(k) for k in ("temperature", "vibration", "voltage", "current", "rpm", "pressure", "speed", "battery_soc", "sensor_status")},
                "timestamp": now,
            }

        # Documented rule-based fallback
        is_anom = len(abnormal_params) > 0
        cat = "normal"
        if is_anom:
            joined = " ".join(abnormal_params)
            if "disconnected" in joined:
                cat = "sensor_malfunction"
            elif "temperature" in joined:
                cat = "high_temperature"
            elif "vibration" in joined:
                cat = "excessive_vibration"
            elif "voltage" in joined:
                cat = "low_voltage"
            elif "current" in joined:
                cat = "high_current"
            elif "rpm" in joined:
                cat = "abnormal_rpm"
            else:
                cat = "equipment_degradation"
        score = min(0.95, 0.25 + 0.25 * len(abnormal_params)) if is_anom else 0.08
        return {
            "equipment_id": equipment_id,
            "is_anomaly": is_anom,
            "predicted_fault_category": cat,
            "anomaly_score": round(score, 4),
            "confidence": None,
            "severity": "critical" if len(abnormal_params) >= 2 else ("warning" if is_anom else "normal"),
            "model_used": "rule_based_fallback",
            "explanation": explanation if is_anom else "Rule-based check: all sensors nominal.",
            "abnormal_parameters": abnormal_params,
            "sensor_snapshot": {k: telemetry.get(k) for k in ("temperature", "vibration", "voltage", "current", "rpm", "pressure", "speed", "battery_soc", "sensor_status")},
            "timestamp": now,
        }


ai_service = AIService()
