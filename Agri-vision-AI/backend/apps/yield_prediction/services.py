from django.db.models import Avg

from apps.ml_models.services import ModelRegistry, PredictionTimer, load_metrics_file, log_prediction
from apps.yield_prediction.models import ActualYieldRecord, YieldPrediction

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


def _historical_yield(user, payload, farm=None):
    if payload.get("historical_yield") is not None:
        return float(payload["historical_yield"])
    records = ActualYieldRecord.objects.filter(
        user=user,
        crop_name__iexact=payload["crop_name"],
        season__iexact=payload["season"],
        year__lt=payload["year"],
    )
    if farm:
        records = records.filter(farm=farm)
    value = records.aggregate(value=Avg("actual_yield"))["value"]
    return round(float(value), 6) if value is not None else None


def predict_yield(user, payload, farm=None, crop=None):
    import pandas as pd

    timer = PredictionTimer()
    model_record = None
    try:
        model_record, pipeline = ModelRegistry.load_joblib(TASK)
        crop_name = crop.name if crop else payload["crop_name"]
        historical_yield = _historical_yield(user, {**payload, "crop_name": crop_name}, farm=farm)
        frame = pd.DataFrame(
            [
                {
                    "crop": crop_name,
                    "year": payload["year"],
                    "season": payload["season"],
                    "state": payload["state"],
                    "area": payload["area_hectares"],
                    "fertilizer": payload["fertilizer"],
                    "pesticide": payload["pesticide"],
                    "rainfall": payload["rainfall"],
                    "temperature": payload["temperature"],
                    "humidity": payload["humidity"],
                    "nitrogen": payload["nitrogen"],
                    "phosphorus": payload["phosphorus"],
                    "potassium": payload["potassium"],
                    "soil_ph": payload["soil_ph"],
                    "historical_yield": historical_yield,
                }
            ]
        )[FEATURES]
        predicted = max(float(pipeline.predict(frame)[0]), 0.0)
        metrics = load_metrics_file(model_record)
        residual_low = float(metrics.get("residual_p10", 0.0) or 0.0)
        residual_high = float(metrics.get("residual_p90", 0.0) or 0.0)
        feature_importance = metrics.get("feature_importance", [])
        prediction = YieldPrediction.objects.create(
            user=user,
            farm=farm,
            crop=crop,
            model=model_record,
            crop_name=crop_name,
            season=payload["season"],
            state=payload["state"],
            year=payload["year"],
            area_hectares=payload["area_hectares"],
            rainfall=payload["rainfall"],
            temperature=payload["temperature"],
            humidity=payload["humidity"],
            nitrogen=payload["nitrogen"],
            phosphorus=payload["phosphorus"],
            potassium=payload["potassium"],
            soil_ph=payload["soil_ph"],
            fertilizer=payload["fertilizer"],
            pesticide=payload["pesticide"],
            historical_yield=historical_yield,
            predicted_yield=round(predicted, 6),
            confidence_low=round(max(predicted + residual_low, 0.0), 6),
            confidence_high=round(max(predicted + residual_high, predicted), 6),
            features_used=frame.to_dict(orient="records")[0],
            model_metrics={
                "r2": metrics.get("r2"),
                "mae": metrics.get("mae"),
                "rmse": metrics.get("rmse"),
                "mape_percent": metrics.get("mape_percent"),
                "residual_p10": residual_low,
                "residual_p90": residual_high,
                "feature_importance": feature_importance[:10],
                "unit": "tonnes/hectare",
                "note": "The interval uses the 10th-90th percentile of chronological holdout residuals.",
            },
        )
        log_prediction(
            TASK,
            model_record,
            user,
            {**payload, "crop_name": crop_name, "historical_yield_resolved": historical_yield},
            {
                "predicted_yield": prediction.predicted_yield,
                "confidence_low": prediction.confidence_low,
                "confidence_high": prediction.confidence_high,
            },
            timer.elapsed_ms,
        )
        return prediction, model_record
    except Exception as exc:
        log_prediction(TASK, model_record, user, payload, {}, timer.elapsed_ms, success=False, error_message=str(exc))
        raise
