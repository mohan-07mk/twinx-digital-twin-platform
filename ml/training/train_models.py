"""Reproducible synthetic dataset generation & ML model training for TWINX.

Trains:
  1. Isolation Forest (unsupervised anomaly detector fit on normal operating samples)
  2. Random Forest Classifier (supervised multi-class fault classifier)

Persists artifacts to ml/models/ and real evaluation metrics to ml/evaluation/metrics.json.
"""

from datetime import datetime, timezone
import json
from pathlib import Path
import random
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app.ai.features import FAULT_CLASSES, FEATURE_NAMES, extract_features  # noqa: E402
from app.simulation.profiles import load_equipment_profiles  # noqa: E402
from app.simulation.sensor_simulator import SensorSimulator  # noqa: E402


DATASETS_DIR = ROOT_DIR / "ml" / "datasets"
MODELS_DIR = ROOT_DIR / "ml" / "models"
EVAL_DIR = ROOT_DIR / "ml" / "evaluation"

SEED = 42


def generate_dataset(samples_per_class_per_type: int = 160, seed: int = SEED) -> pd.DataFrame:
    profiles = load_equipment_profiles()
    rng = random.Random(seed)
    rows = []

    class_to_fault = {
        "normal": None,
        "high_temperature": "high_temperature",
        "excessive_vibration": "excessive_vibration",
        "low_voltage": "low_voltage",
        "high_current": "high_current",
        "abnormal_rpm": "abnormal_rpm",
        "sensor_malfunction": "sensor_disconnect",
        "equipment_degradation": "performance_degradation",
    }

    eq_id_counter = 1
    for eq_type, profile in profiles.items():
        for label in FAULT_CLASSES:
            sim = SensorSimulator(seed=seed + eq_id_counter * 17)
            fault_type = class_to_fault[label]
            # Warm up state so readings sit realistically in fault/nominal regime
            warmup = 18 if label in ("high_temperature", "equipment_degradation") else 6
            active_faults = (
                [{"fault_type": fault_type, "severity": rng.uniform(0.65, 1.0)}]
                if fault_type
                else []
            )
            for t in range(warmup + samples_per_class_per_type):
                if t >= warmup and fault_type and t % 20 == 0:
                    active_faults = [{"fault_type": fault_type, "severity": rng.uniform(0.55, 1.0)}]
                sample = sim.generate(
                    equipment_id=eq_id_counter,
                    equipment_type=eq_type,
                    profile=profile,
                    mode="fault" if fault_type else "normal",
                    speed=1.0,
                    active_faults=active_faults,
                    tick=t,
                )
                if t < warmup:
                    continue
                feats = extract_features(sample, profile)
                row = {
                    "equipment_type": eq_type,
                    "label": label,
                    "is_anomaly": 0 if label == "normal" else 1,
                }
                for name, val in zip(FEATURE_NAMES, feats):
                    row[name] = val
                rows.append(row)
            eq_id_counter += 1

    df = pd.DataFrame(rows)
    df = df.sample(frac=1.0, random_state=seed).reset_index(drop=True)
    return df


def train_and_evaluate() -> dict:
    DATASETS_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    EVAL_DIR.mkdir(parents=True, exist_ok=True)

    # Generate independent train and test trajectories with disjoint random seeds
    # to eliminate temporal autocorrelation leakage across consecutive ticks.
    print("[TWINX ML] Generating leak-free train (seed=42) and test (seed=1337) datasets...")
    df_train = generate_dataset(samples_per_class_per_type=135, seed=SEED)
    df_test = generate_dataset(samples_per_class_per_type=45, seed=1337)
    df = pd.concat([df_train.assign(split="train"), df_test.assign(split="test")], ignore_index=True)
    dataset_path = DATASETS_DIR / "twinx_synthetic_telemetry.csv"
    df.to_csv(dataset_path, index=False)
    print(f"[TWINX ML] Saved {len(df)} rows ({len(df_train)} train / {len(df_test)} test) to {dataset_path}")

    X_train = df_train[FEATURE_NAMES].values.astype(np.float64)
    y_cls_train = df_train["label"].values
    y_bin_train = df_train["is_anomaly"].values

    X_test = df_test[FEATURE_NAMES].values.astype(np.float64)
    y_cls_test = df_test["label"].values
    y_bin_test = df_test["is_anomaly"].values

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # 1. Isolation Forest fit strictly on NORMAL training samples
    X_train_normal = X_train_scaled[y_bin_train == 0]
    iso_forest = IsolationForest(
        n_estimators=200,
        contamination=0.04,
        random_state=SEED,
        n_jobs=1,
    )
    iso_forest.fit(X_train_normal)

    iso_pred_raw = iso_forest.predict(X_test_scaled)  # -1 anomaly, 1 normal
    iso_pred_bin = np.where(iso_pred_raw == -1, 1, 0)

    iso_metrics = {
        "accuracy": round(float(accuracy_score(y_bin_test, iso_pred_bin)), 4),
        "precision": round(float(precision_score(y_bin_test, iso_pred_bin, zero_division=0)), 4),
        "recall": round(float(recall_score(y_bin_test, iso_pred_bin, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_bin_test, iso_pred_bin, zero_division=0)), 4),
        "confusion_matrix": confusion_matrix(y_bin_test, iso_pred_bin).tolist(),
        "labels": ["normal", "anomaly"],
    }

    # 2. Random Forest multi-class fault classifier (n_jobs=1 avoids per-tick overhead)
    rf_clf = RandomForestClassifier(
        n_estimators=220,
        max_depth=16,
        min_samples_leaf=2,
        random_state=SEED,
        n_jobs=1,
        class_weight="balanced",
    )
    rf_clf.fit(X_train_scaled, y_cls_train)
    rf_pred = rf_clf.predict(X_test_scaled)

    labels_sorted = sorted(FAULT_CLASSES)
    rf_cm = confusion_matrix(y_cls_test, rf_pred, labels=labels_sorted).tolist()
    rf_report = classification_report(
        y_cls_test, rf_pred, labels=labels_sorted, output_dict=True, zero_division=0
    )

    rf_metrics = {
        "accuracy": round(float(accuracy_score(y_cls_test, rf_pred)), 4),
        "precision_weighted": round(float(precision_score(y_cls_test, rf_pred, average="weighted", zero_division=0)), 4),
        "recall_weighted": round(float(recall_score(y_cls_test, rf_pred, average="weighted", zero_division=0)), 4),
        "f1_weighted": round(float(f1_score(y_cls_test, rf_pred, average="weighted", zero_division=0)), 4),
        "labels": labels_sorted,
        "confusion_matrix": rf_cm,
        "per_class": {
            k: {
                "precision": round(float(v["precision"]), 4),
                "recall": round(float(v["recall"]), 4),
                "f1_score": round(float(v["f1-score"]), 4),
                "support": int(v["support"]),
            }
            for k, v in rf_report.items()
            if k in labels_sorted
        },
        "feature_importances": {
            name: round(float(imp), 4)
            for name, imp in sorted(
                zip(FEATURE_NAMES, rf_clf.feature_importances_),
                key=lambda x: x[1],
                reverse=True,
            )
        },
    }

    # Persist artifacts
    joblib.dump(scaler, MODELS_DIR / "scaler.joblib")
    joblib.dump(iso_forest, MODELS_DIR / "isolation_forest.joblib")
    joblib.dump(rf_clf, MODELS_DIR / "random_forest_classifier.joblib")

    metrics = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "seed": SEED,
        "test_seed": 1337,
        "split_strategy": "disjoint_simulation_runs",
        "dataset_rows": int(len(df)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "feature_names": FEATURE_NAMES,
        "dataset_note": (
            "Reproducible synthetic dataset with disjoint train (seed=42) and test (seed=1337) "
            "simulation trajectories to prevent temporal autocorrelation leakage. "
            "These metrics reflect synthetic simulation profiles, NOT real-world field fleet performance."
        ),
        "isolation_forest": iso_metrics,
        "random_forest": rf_metrics,
    }

    metrics_path = EVAL_DIR / "metrics.json"
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print("[TWINX ML] Isolation Forest ->", iso_metrics["f1_score"], "F1 |", iso_metrics["precision"], "P |", iso_metrics["recall"], "R")
    print("[TWINX ML] Random Forest    ->", rf_metrics["f1_weighted"], "F1 |", rf_metrics["precision_weighted"], "P |", rf_metrics["recall_weighted"], "R")
    print(f"[TWINX ML] Saved models to {MODELS_DIR} and metrics to {metrics_path}")
    return metrics


if __name__ == "__main__":
    train_and_evaluate()
