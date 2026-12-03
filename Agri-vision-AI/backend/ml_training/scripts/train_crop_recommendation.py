import argparse
import json
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from ml_training.pipelines import CropFeatureEngineer
from ml_training.scripts.common import (
    ARTIFACT_DIR,
    CROP_URL,
    DATA_DIR,
    REPORT_DIR,
    dataset_info,
    download_file,
    ensure_directories,
    update_manifest,
    write_json,
)

TASK = "CROP_RECOMMENDATION"
FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]


def load_dataset(path):
    if not path.exists():
        download_file(CROP_URL, path)
    frame = pd.read_csv(path)
    frame.columns = [column.strip() for column in frame.columns]
    frame["label"] = frame["label"].astype(str).str.strip().str.title()
    for column in FEATURES:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame = frame.dropna(subset=FEATURES + ["label"]).drop_duplicates()
    return frame


def candidate_models():
    return {
        "logistic_regression": LogisticRegression(max_iter=4000, random_state=42),
        "random_forest": RandomForestClassifier(
            n_estimators=350,
            max_depth=None,
            min_samples_leaf=1,
            class_weight="balanced_subsample",
            random_state=42,
            n_jobs=-1,
        ),
        "extra_trees": ExtraTreesClassifier(
            n_estimators=350,
            class_weight="balanced",
            random_state=42,
            n_jobs=-1,
        ),
        "hist_gradient_boosting": HistGradientBoostingClassifier(max_iter=250, random_state=42),
        "svc_rbf": SVC(C=3.0, gamma="scale", probability=True, class_weight="balanced", random_state=42),
    }


def build_pipeline(model):
    return Pipeline(
        [
            ("features", CropFeatureEngineer()),
            ("scaler", StandardScaler()),
            ("model", model),
        ]
    )


def aggregate_importances(pipeline, feature_names):
    model = pipeline.named_steps["model"]
    importances = getattr(model, "feature_importances_", None)
    if importances is None:
        coefficients = getattr(model, "coef_", None)
        if coefficients is not None:
            importances = np.abs(coefficients).mean(axis=0)
        else:
            return []
    importance_map = {
        "N": ["N", "npk_total", "n_to_p_ratio"],
        "P": ["P", "npk_total", "n_to_p_ratio"],
        "K": ["K", "npk_total"],
        "temperature": ["temperature", "climate_index", "rainfall_per_temp"],
        "humidity": ["humidity", "climate_index"],
        "ph": ["ph"],
        "rainfall": ["rainfall", "rainfall_per_temp"],
    }
    lookup = {name: float(value) for name, value in zip(feature_names, importances)}
    aggregated = []
    for raw_feature, related in importance_map.items():
        value = sum(lookup.get(name, 0.0) for name in related)
        aggregated.append({"feature": raw_feature, "importance": round(value, 6)})
    total = sum(item["importance"] for item in aggregated) or 1.0
    for item in aggregated:
        item["importance_percent"] = round(item["importance"] / total * 100, 2)
    return sorted(aggregated, key=lambda item: item["importance"], reverse=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=Path, default=DATA_DIR / "crop_recommendation.csv")
    args = parser.parse_args()
    ensure_directories()
    frame = load_dataset(args.csv)
    X = frame[FEATURES]
    y = frame["label"]
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y,
    )
    splitter = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    comparison = []
    fitted = {}
    for name, model in candidate_models().items():
        pipeline = build_pipeline(model)
        scores = cross_val_score(pipeline, X_train, y_train, cv=splitter, scoring="f1_macro", n_jobs=-1)
        pipeline.fit(X_train, y_train)
        predictions = pipeline.predict(X_test)
        comparison.append(
            {
                "model": name,
                "cv_f1_macro_mean": round(float(scores.mean()), 6),
                "cv_f1_macro_std": round(float(scores.std()), 6),
                "test_accuracy": round(float(accuracy_score(y_test, predictions)), 6),
                "test_f1_macro": round(float(f1_score(y_test, predictions, average="macro", zero_division=0)), 6),
            }
        )
        fitted[name] = pipeline
    best_name = max(comparison, key=lambda item: item["cv_f1_macro_mean"])["model"]
    best_pipeline = fitted[best_name]
    predictions = best_pipeline.predict(X_test)
    classes = sorted(y.unique().tolist())
    report = classification_report(y_test, predictions, output_dict=True, zero_division=0)
    matrix = confusion_matrix(y_test, predictions, labels=classes)
    metrics = {
        "task": TASK,
        "selected_model": best_name,
        "accuracy": round(float(accuracy_score(y_test, predictions)), 6),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_test, predictions)), 6),
        "precision_macro": round(float(precision_score(y_test, predictions, average="macro", zero_division=0)), 6),
        "recall_macro": round(float(recall_score(y_test, predictions, average="macro", zero_division=0)), 6),
        "f1_macro": round(float(f1_score(y_test, predictions, average="macro", zero_division=0)), 6),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "classes": classes,
        "model_comparison": sorted(comparison, key=lambda item: item["cv_f1_macro_mean"], reverse=True),
        "classification_report": report,
    }
    feature_names = list(best_pipeline.named_steps["features"].get_feature_names_out())
    metrics["feature_importance"] = aggregate_importances(best_pipeline, feature_names)
    model_path = ARTIFACT_DIR / "crop_recommendation" / "crop_recommendation_pipeline.joblib"
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_pipeline, model_path)
    metrics_path = ARTIFACT_DIR / "crop_recommendation" / "metrics.json"
    write_json(metrics_path, metrics)
    write_json(ARTIFACT_DIR / "crop_recommendation" / "classes.json", classes)
    report_dir = REPORT_DIR / "crop_recommendation"
    report_dir.mkdir(parents=True, exist_ok=True)
    plt.figure(figsize=(14, 12))
    sns.heatmap(matrix, cmap="Greens", xticklabels=classes, yticklabels=classes, cbar=True)
    plt.title(f"Crop recommendation confusion matrix ({best_name})")
    plt.xlabel("Predicted crop")
    plt.ylabel("Actual crop")
    plt.xticks(rotation=90)
    plt.yticks(rotation=0)
    plt.tight_layout()
    plt.savefig(report_dir / "confusion_matrix.png", dpi=150)
    plt.close()
    comparison_frame = pd.DataFrame(comparison).sort_values("cv_f1_macro_mean", ascending=False)
    fig, axis = plt.subplots(figsize=(10, 5))
    axis.barh(comparison_frame["model"], comparison_frame["cv_f1_macro_mean"], color="#1f7a4d")
    axis.set_xlabel("Cross-validated macro F1")
    axis.set_title("Crop recommendation model comparison")
    plt.tight_layout()
    plt.savefig(report_dir / "model_comparison.png", dpi=150)
    plt.close()
    update_manifest(
        TASK,
        {
            "name": "Crop Recommendation",
            "version": "1.0.0",
            "task": TASK,
            "algorithm": best_name,
            "artifact_file": str(model_path.relative_to(ARTIFACT_DIR)).replace("\\", "/"),
            "metrics_file": str(metrics_path.relative_to(ARTIFACT_DIR)).replace("\\", "/"),
            "metrics": metrics,
            "features": FEATURES,
            "classes": classes,
            "dataset": dataset_info(
                "Crop Recommendation Dataset",
                CROP_URL,
                "See source repository; dataset is widely distributed for educational/research use.",
                len(frame),
                FEATURES,
                "label",
                "The dataset is balanced across 22 crop classes. Training and test sets are stratified; preprocessing is fitted only on the training split.",
            ),
            "description": "Random Forest / scikit-learn pipeline trained on N, P, K, temperature, humidity, pH, and rainfall.",
        },
    )
    print(json.dumps({"selected_model": best_name, "metrics": {key: metrics[key] for key in ("accuracy", "f1_macro", "train_rows", "test_rows")}}, indent=2))


if __name__ == "__main__":
    main()
