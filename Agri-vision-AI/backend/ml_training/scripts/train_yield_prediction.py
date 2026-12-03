import argparse
import json
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import ExtraTreesRegressor, GradientBoostingRegressor, HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import TimeSeriesSplit, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml_training.pipelines import YieldFeatureEngineer
from ml_training.scripts.common import (
    ARTIFACT_DIR,
    DATA_DIR,
    REPORT_DIR,
    YIELD_URL,
    dataset_info,
    download_file,
    ensure_directories,
    extract_zip,
    update_manifest,
    write_json,
)

TASK = "YIELD_PREDICTION"
FEATURES = [
    "crop",
    "year",
    "season",
    "state",
    "area",
    "fertilizer",
    "pesticide",
    "rainfall",
    "temperature",
    "humidity",
    "nitrogen",
    "phosphorus",
    "potassium",
    "soil_ph",
    "historical_yield",
]
CATEGORICAL_FEATURES = list(YieldFeatureEngineer.categorical_features)
NUMERIC_FEATURES = list(YieldFeatureEngineer.numeric_features)


def prepare_dataset(data_root):
    archive = data_root / "crop_yield_soil_weather.zip"
    extracted = data_root / "yield_dataset"
    if not extracted.exists() or not any(extracted.iterdir()):
        download_file(YIELD_URL, archive)
        extract_zip(archive, extracted)
    candidates = list(extracted.rglob("crop_yield.csv"))
    if not candidates:
        raise FileNotFoundError("crop_yield.csv was not found in the downloaded archive.")
    root = candidates[0].parent
    crop_frame = pd.read_csv(root / "crop_yield.csv")
    soil_frame = pd.read_csv(root / "state_soil_data.csv")
    weather_frame = pd.read_csv(root / "state_weather_data_1997_2020.csv")
    for frame in (crop_frame, soil_frame, weather_frame):
        frame.columns = [column.strip() for column in frame.columns]
    for frame, columns in ((crop_frame, ["crop", "season", "state"]), (soil_frame, ["state"]), (weather_frame, ["state"])):
        for column in columns:
            frame[column] = frame[column].astype(str).str.strip()
    frame = crop_frame.merge(soil_frame, on="state", how="left")
    frame = frame.merge(weather_frame, on=["state", "year"], how="left")
    frame = frame.rename(
        columns={
            "N": "nitrogen",
            "P": "phosphorus",
            "K": "potassium",
            "pH": "soil_ph",
            "avg_temp_c": "temperature",
            "total_rainfall_mm": "rainfall",
            "avg_humidity_percent": "humidity",
        }
    )
    frame = frame.drop(columns=["production"], errors="ignore")
    frame["year"] = pd.to_numeric(frame["year"], errors="coerce")
    frame["area"] = pd.to_numeric(frame["area"], errors="coerce")
    frame["yield"] = pd.to_numeric(frame["yield"], errors="coerce")
    frame = frame[(frame["area"] > 0) & (frame["yield"] > 0) & frame["year"].notna()]
    frame = frame.sort_values(["state", "crop", "year"]).reset_index(drop=True)
    frame["historical_yield"] = frame.groupby(["state", "crop"], dropna=False)["yield"].transform(
        lambda series: series.shift(1).expanding().mean()
    )
    for column in ("fertilizer", "pesticide"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame = frame.drop_duplicates(subset=["crop", "year", "season", "state", "area"])
    return frame


def candidate_models():
    return {
        "ridge_regression": Ridge(alpha=1.0),
        "random_forest": RandomForestRegressor(n_estimators=280, min_samples_leaf=2, random_state=42, n_jobs=-1),
        "extra_trees": ExtraTreesRegressor(n_estimators=280, min_samples_leaf=2, random_state=42, n_jobs=-1),
        "hist_gradient_boosting": HistGradientBoostingRegressor(max_iter=300, learning_rate=0.06, random_state=42),
        "gradient_boosting": GradientBoostingRegressor(n_estimators=220, learning_rate=0.05, max_depth=4, random_state=42),
    }


def build_pipeline(model):
    numeric_pipeline = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipeline = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    preprocessor = ColumnTransformer(
        [
            ("numeric", numeric_pipeline, NUMERIC_FEATURES),
            ("categorical", categorical_pipeline, CATEGORICAL_FEATURES),
        ]
    )
    return Pipeline(
        [
            ("features", YieldFeatureEngineer()),
            ("preprocessor", preprocessor),
            ("model", TransformedTargetRegressor(regressor=model, func=np.log1p, inverse_func=np.expm1)),
        ]
    )


def safe_mape(actual, predicted):
    mask = actual != 0
    if not mask.any():
        return None
    return float(np.mean(np.abs((actual[mask] - predicted[mask]) / actual[mask])) * 100)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", type=Path, default=DATA_DIR)
    args = parser.parse_args()
    ensure_directories()
    frame = prepare_dataset(args.data_root)
    frame = frame.dropna(subset=["yield", "year"])
    train = frame[frame["year"] <= 2018].copy().sort_values("year").reset_index(drop=True)
    test = frame[frame["year"] >= 2019].copy()
    if len(train) < 1000 or len(test) < 100:
        raise RuntimeError("The yield dataset did not produce enough training/test rows.")
    X_train, y_train = train[FEATURES], train["yield"].astype(float)
    X_test, y_test = test[FEATURES], test["yield"].astype(float)
    splitter = TimeSeriesSplit(n_splits=3)
    comparison = []
    fitted = {}
    for name, model in candidate_models().items():
        pipeline = build_pipeline(model)
        scores = cross_val_score(pipeline, X_train, y_train, cv=splitter, scoring="r2", n_jobs=-1)
        pipeline.fit(X_train, y_train)
        predictions = pipeline.predict(X_test)
        comparison.append(
            {
                "model": name,
                "cv_r2_mean": round(float(np.nanmean(scores)), 6),
                "cv_r2_std": round(float(np.nanstd(scores)), 6),
                "test_r2": round(float(r2_score(y_test, predictions)), 6),
                "test_mae": round(float(mean_absolute_error(y_test, predictions)), 6),
                "test_rmse": round(float(np.sqrt(mean_squared_error(y_test, predictions))), 6),
            }
        )
        fitted[name] = pipeline
    best_name = max(comparison, key=lambda item: item["cv_r2_mean"])["model"]
    best_pipeline = fitted[best_name]
    predictions = best_pipeline.predict(X_test)
    residuals = y_test.to_numpy() - predictions
    metrics = {
        "task": TASK,
        "selected_model": best_name,
        "r2": round(float(r2_score(y_test, predictions)), 6),
        "mae": round(float(mean_absolute_error(y_test, predictions)), 6),
        "rmse": round(float(np.sqrt(mean_squared_error(y_test, predictions))), 6),
        "mape_percent": round(safe_mape(y_test.to_numpy(), predictions) or 0.0, 6),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "train_year_max": int(train["year"].max()),
        "test_year_min": int(test["year"].min()),
        "residual_p10": round(float(np.percentile(residuals, 10)), 6),
        "residual_p90": round(float(np.percentile(residuals, 90)), 6),
        "residual_std": round(float(np.std(residuals)), 6),
        "model_comparison": sorted(comparison, key=lambda item: item["cv_r2_mean"], reverse=True),
    }
    importance = permutation_importance(
        best_pipeline,
        X_test,
        y_test,
        n_repeats=3,
        random_state=42,
        n_jobs=-1,
        scoring="r2",
    )
    metrics["feature_importance"] = sorted(
        [
            {"feature": feature, "importance": round(float(value), 6)}
            for feature, value in zip(FEATURES, importance.importances_mean)
        ],
        key=lambda item: item["importance"],
        reverse=True,
    )
    model_path = ARTIFACT_DIR / "yield_prediction" / "yield_prediction_pipeline.joblib"
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_pipeline, model_path)
    metrics_path = ARTIFACT_DIR / "yield_prediction" / "metrics.json"
    write_json(metrics_path, metrics)
    sample = pd.DataFrame({"actual": y_test.to_numpy(), "predicted": predictions}).sample(
        n=min(500, len(predictions)), random_state=42
    )
    report_dir = REPORT_DIR / "yield_prediction"
    report_dir.mkdir(parents=True, exist_ok=True)
    plt.figure(figsize=(7, 6))
    plt.scatter(sample["actual"], sample["predicted"], alpha=0.45, color="#1f7a4d", edgecolors="none")
    upper = float(max(sample["actual"].max(), sample["predicted"].max()))
    plt.plot([0, upper], [0, upper], color="#b5651d", linestyle="--", linewidth=1.5)
    plt.xlabel("Actual yield (tonnes/hectare)")
    plt.ylabel("Predicted yield (tonnes/hectare)")
    plt.title(f"Actual vs predicted yield ({best_name})")
    plt.tight_layout()
    plt.savefig(report_dir / "actual_vs_predicted.png", dpi=150)
    plt.close()
    comparison_frame = pd.DataFrame(comparison).sort_values("cv_r2_mean", ascending=False)
    fig, axis = plt.subplots(figsize=(10, 5))
    axis.barh(comparison_frame["model"], comparison_frame["cv_r2_mean"], color="#2f5d3a")
    axis.set_xlabel("Cross-validated R²")
    axis.set_title("Yield prediction model comparison")
    plt.tight_layout()
    plt.savefig(report_dir / "model_comparison.png", dpi=150)
    plt.close()
    write_json(report_dir / "sample_actual_vs_predicted.json", sample.to_dict(orient="records"))
    update_manifest(
        TASK,
        {
            "name": "Crop Yield Prediction",
            "version": "1.0.0",
            "task": TASK,
            "algorithm": best_name,
            "artifact_file": str(model_path.relative_to(ARTIFACT_DIR)).replace("\\", "/"),
            "metrics_file": str(metrics_path.relative_to(ARTIFACT_DIR)).replace("\\", "/"),
            "metrics": metrics,
            "features": FEATURES,
            "dataset": dataset_info(
                "Crop Yield Data with Soil and Weather",
                "https://www.kaggle.com/datasets/anshumish/crop-yield-data-with-soil-and-weather-dataset",
                "CC0: Public Domain",
                len(frame),
                FEATURES,
                "yield",
                "Historical records were merged with state soil profiles and state-year weather. The split is chronological (training through 2018; testing 2019-2020). Historical yield uses prior-year expanding means only.",
            ),
            "description": "Chronological crop-yield regression using crop, area, soil nutrients, rainfall, temperature, humidity, fertilizer, pesticide, and prior yield.",
        },
    )
    print(json.dumps({"selected_model": best_name, "metrics": {key: metrics[key] for key in ("r2", "mae", "rmse", "train_rows", "test_rows")}}, indent=2))


if __name__ == "__main__":
    main()
