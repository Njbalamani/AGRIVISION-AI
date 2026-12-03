import json
import logging
import time
from functools import lru_cache
from pathlib import Path

import joblib
from django.conf import settings

from apps.ml_models.models import MLModel, PredictionLog
from core.exceptions import ModelUnavailableError

logger = logging.getLogger(__name__)


def _cache_key(path):
    stat = path.stat()
    return (str(path), stat.st_mtime_ns, stat.st_size)


@lru_cache(maxsize=8)
def _load_joblib_cached(path_string, mtime_ns, size):
    return joblib.load(path_string)


@lru_cache(maxsize=4)
def _load_keras_cached(path_string, mtime_ns, size):
    try:
        import tensorflow as tf
    except ImportError as exc:
        raise ModelUnavailableError(
            "The disease model exists but TensorFlow is not installed. Install requirements.txt to enable image inference."
        ) from exc
    return tf.keras.models.load_model(path_string, compile=False)


def _normalise_json(value):
    if isinstance(value, dict):
        return {str(key): _normalise_json(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_normalise_json(item) for item in value]
    if hasattr(value, "item"):
        return value.item()
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


class ModelRegistry:
    @staticmethod
    def active_model(task):
        model = (
            MLModel.objects.filter(task=task, is_active=True, status=MLModel.Status.ACTIVE)
            .order_by("-trained_at", "-created_at")
            .first()
        )
        if not model:
            raise ModelUnavailableError(
                f"No active {task.replace('_', ' ').lower()} model is registered. "
                "Train the model and run `python manage.py sync_ml_models`."
            )
        return model

    @staticmethod
    def artifact_path(model, field="artifact_path"):
        relative = getattr(model, field, "")
        if not relative:
            raise ModelUnavailableError(f"Model {model.name} does not define {field}.")
        path = (settings.ML_ARTIFACTS_DIR / relative).resolve()
        root = settings.ML_ARTIFACTS_DIR.resolve()
        if root not in path.parents and path != root:
            raise ModelUnavailableError("The registered model artifact path is invalid.")
        if not path.exists():
            raise ModelUnavailableError(
                f"The registered artifact for {model.name} is missing at {path}. Retrain or resync model metadata."
            )
        return path

    @classmethod
    def load_joblib(cls, task):
        model = cls.active_model(task)
        path = cls.artifact_path(model)
        return model, _load_joblib_cached(*_cache_key(path))

    @classmethod
    def load_disease_model(cls, task="DISEASE_DETECTION"):
        model = cls.active_model(task)
        path = cls.artifact_path(model)
        return model, _load_keras_cached(*_cache_key(path))


def log_prediction(task, model, user, input_data, output_data, latency_ms, success=True, error_message=""):
    try:
        PredictionLog.objects.create(
            model=model,
            task=task,
            user=user if getattr(user, "is_authenticated", False) else None,
            input_data=_normalise_json(input_data),
            output_data=_normalise_json(output_data),
            latency_ms=round(float(latency_ms), 2),
            success=success,
            error_message=error_message[:500],
        )
    except Exception:
        logger.exception("Unable to persist prediction log")


class PredictionTimer:
    def __init__(self):
        self.started = time.perf_counter()

    @property
    def elapsed_ms(self):
        return (time.perf_counter() - self.started) * 1000


def load_metrics_file(model):
    relative = (model.metadata or {}).get("metrics_file", "")
    if relative:
        path = (settings.ML_ARTIFACTS_DIR / relative).resolve()
        if settings.ML_ARTIFACTS_DIR.resolve() in path.parents and path.exists():
            with path.open("r", encoding="utf-8") as handle:
                return json.load(handle)
    return model.metrics or {}
