import json
from pathlib import Path

import numpy as np
from django.conf import settings
from django.utils import timezone
from PIL import Image

from apps.disease_detection.models import DiseaseDetection, DiseaseInfo
from apps.ml_models.services import ModelRegistry, PredictionTimer, log_prediction
from core.exceptions import ModelUnavailableError
from core.utils import validate_image_upload

TASK = "DISEASE_DETECTION"


def parse_label(label):
    value = str(label)
    if "___" in value:
        crop_part, disease_part = value.split("___", 1)
    else:
        parts = value.split("_")
        crop_part = parts[0]
        disease_part = "_".join(parts[1:]) or value
    crop_name = crop_part.replace("__", " ").replace("_", " ").strip()
    disease_name = disease_part.replace("__", " ").replace("_", " ").strip()
    is_healthy = "healthy" in disease_name.lower()
    return crop_name, disease_name, is_healthy


def _load_class_names(model):
    relative = (model.metadata or {}).get("labels_file", "")
    if relative:
        path = (settings.ML_ARTIFACTS_DIR / relative).resolve()
        if settings.ML_ARTIFACTS_DIR.resolve() in path.parents and path.exists():
            with path.open("r", encoding="utf-8") as handle:
                return json.load(handle)
    names = (model.metadata or {}).get("class_names") or model.metrics.get("classes")
    if not names:
        raise ModelUnavailableError("The disease model has no class-name mapping. Retrain or resync the model.")
    return list(names)


def _prepare_image(uploaded_file, image_size):
    image = Image.open(uploaded_file)
    image = image.convert("RGB")
    image = image.resize((image_size, image_size), Image.Resampling.LANCZOS)
    array = np.asarray(image, dtype=np.float32)
    uploaded_file.seek(0)
    return np.expand_dims(array, axis=0)


def _recommendations(info, is_healthy):
    if is_healthy:
        return [
            "No disease was detected by the benchmark classifier. Continue routine scouting and good crop hygiene.",
            "Keep leaves dry where possible and remove severely affected volunteer plants.",
        ]
    if info:
        return [item for item in [info.treatment, info.prevention] if item]
    return [
        "Isolate or remove severely affected plant material and avoid moving it through healthy rows.",
        "Avoid overhead irrigation and sanitize tools between plants.",
        "Confirm the diagnosis with a local agricultural extension officer or plant clinic before applying pesticides.",
    ]


def detect_disease(user, uploaded_file, farm=None, crop=None):
    timer = PredictionTimer()
    model_record = None
    try:
        dimensions = validate_image_upload(uploaded_file)
        model_record, keras_model = ModelRegistry.load_disease_model(TASK)
        class_names = _load_class_names(model_record)
        image_size = int((model_record.metadata or {}).get("image_size", 128))
        batch = _prepare_image(uploaded_file, image_size)
        probabilities = keras_model.predict(batch, verbose=0)[0]
        ranked_indices = np.argsort(probabilities)[::-1]
        top_predictions = [
            {
                "label": class_names[index],
                "confidence": round(float(probabilities[index]), 6),
            }
            for index in ranked_indices[:5]
        ]
        predicted_label = top_predictions[0]["label"]
        confidence = top_predictions[0]["confidence"]
        crop_name, disease_name, is_healthy = parse_label(predicted_label)
        info = DiseaseInfo.objects.filter(label__iexact=predicted_label).first()
        if info:
            crop_name = info.crop_name or crop_name
            disease_name = info.disease_name or disease_name
            is_healthy = info.is_healthy
        upload_name = Path(getattr(uploaded_file, "name", "leaf.jpg")).name
        detection = DiseaseDetection.objects.create(
            user=user,
            farm=farm,
            crop=crop,
            model=model_record,
            image=uploaded_file,
            status=DiseaseDetection.Status.COMPLETED,
            predicted_label=predicted_label,
            crop_name=crop_name,
            disease_name=disease_name,
            confidence=confidence,
            is_healthy=is_healthy,
            top_predictions=top_predictions,
            recommendations=_recommendations(info, is_healthy),
            completed_at=timezone.now(),
        )
        log_prediction(
            TASK,
            model_record,
            user,
            {"filename": upload_name, "dimensions": dimensions, "farm": getattr(farm, "id", None)},
            {
                "predicted_label": predicted_label,
                "confidence": confidence,
                "is_healthy": is_healthy,
                "top_predictions": top_predictions,
            },
            timer.elapsed_ms,
        )
        return detection, model_record
    except Exception as exc:
        log_prediction(
            TASK,
            model_record,
            user,
            {"filename": Path(getattr(uploaded_file, "name", "image")).name},
            {},
            timer.elapsed_ms,
            success=False,
            error_message=str(exc),
        )
        raise
