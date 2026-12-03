import numpy as np

from apps.crop_recommendation.models import CropRecommendation
from apps.ml_models.services import ModelRegistry, PredictionTimer, load_metrics_file, log_prediction
from core.exceptions import ModelUnavailableError

TASK = "CROP_RECOMMENDATION"
FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]


def _input_frame(payload):
    import pandas as pd

    return pd.DataFrame(
        [
            {
                "N": payload["nitrogen"],
                "P": payload["phosphorus"],
                "K": payload["potassium"],
                "temperature": payload["temperature"],
                "humidity": payload["humidity"],
                "ph": payload["soil_ph"],
                "rainfall": payload["rainfall"],
            }
        ]
    )[FEATURES]


def recommend_crop(user, payload, farm=None):
    timer = PredictionTimer()
    model_record = None
    try:
        model_record, pipeline = ModelRegistry.load_joblib(TASK)
        frame = _input_frame(payload)
        probabilities = pipeline.predict_proba(frame)[0]
        estimator = pipeline.named_steps.get("model")
        classes = list(getattr(estimator, "classes_", []))
        if not classes:
            raise ModelUnavailableError("The crop recommendation model does not expose class probabilities.")
        ranked = sorted(zip(classes, probabilities), key=lambda item: item[1], reverse=True)
        top_predictions = [
            {"crop": str(crop), "confidence": round(float(probability), 6)}
            for crop, probability in ranked[:5]
        ]
        metrics = load_metrics_file(model_record)
        importance = metrics.get("feature_importance", [])
        labels = {
            "N": "nitrogen",
            "P": "phosphorus",
            "K": "potassium",
            "temperature": "temperature",
            "humidity": "humidity",
            "ph": "soil pH",
            "rainfall": "rainfall",
        }
        explanation_parts = [
            f"{labels.get(item['feature'], item['feature'])} ({item.get('importance_percent', 0):.1f}%)"
            for item in importance[:3]
        ]
        explanation = (
            "The recommendation is the highest-probability class from the trained multiclass model. "
            + (
                f"The strongest global input factors were {', '.join(explanation_parts)}. "
                if explanation_parts
                else ""
            )
            + "Confidence is model probability, not a guarantee of agronomic success."
        )
        recommendation = CropRecommendation.objects.create(
            user=user,
            farm=farm,
            model=model_record,
            nitrogen=payload["nitrogen"],
            phosphorus=payload["phosphorus"],
            potassium=payload["potassium"],
            temperature=payload["temperature"],
            humidity=payload["humidity"],
            soil_ph=payload["soil_ph"],
            rainfall=payload["rainfall"],
            recommended_crop=top_predictions[0]["crop"],
            confidence=top_predictions[0]["confidence"],
            top_predictions=top_predictions,
            input_factors=importance,
            explanation=explanation,
        )
        log_prediction(
            TASK,
            model_record,
            user,
            payload,
            {
                "recommended_crop": recommendation.recommended_crop,
                "confidence": recommendation.confidence,
                "top_predictions": top_predictions,
            },
            timer.elapsed_ms,
        )
        return recommendation, model_record
    except Exception as exc:
        log_prediction(TASK, model_record, user, payload, {}, timer.elapsed_ms, success=False, error_message=str(exc))
        raise
