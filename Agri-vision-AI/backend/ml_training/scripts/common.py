import json
import os
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

BACKEND_DIR = Path(__file__).resolve().parents[2]
ML_DIR = BACKEND_DIR / "ml_training"
DATA_DIR = ML_DIR / "data"
ARTIFACT_DIR = ML_DIR / "artifacts"
REPORT_DIR = ML_DIR / "reports"
MANIFEST_PATH = ARTIFACT_DIR / "manifest.json"
CROP_URL = "https://raw.githubusercontent.com/AbhishekKandoi/Crop-Yield-Prediction-based-on-Indian-Agriculture/main/Crop%20Recommendation%20dataset.csv"
YIELD_URL = "https://www.kaggle.com/api/v1/datasets/download/anshumish/crop-yield-data-with-soil-and-weather-dataset"
PLANTVILLAGE_URL = "https://www.kaggle.com/api/v1/datasets/download/moazeldsokyx/plantvillage"


def ensure_directories():
    for path in (DATA_DIR, ARTIFACT_DIR, REPORT_DIR):
        path.mkdir(parents=True, exist_ok=True)


def download_file(url, destination, overwrite=False):
    destination = Path(destination)
    if destination.exists() and not overwrite:
        return destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".part")
    with urllib.request.urlopen(url, timeout=120) as response, temporary.open("wb") as output:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            output.write(chunk)
    os.replace(temporary, destination)
    return destination


def extract_zip(zip_path, destination):
    destination = Path(destination)
    if destination.exists() and any(destination.iterdir()):
        return destination
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(destination)
    return destination


def write_json(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, default=str)


def update_manifest(task, entry):
    ensure_directories()
    manifest = {}
    if MANIFEST_PATH.exists():
        with MANIFEST_PATH.open("r", encoding="utf-8") as handle:
            manifest = json.load(handle)
    entry = dict(entry)
    entry["trained_at"] = datetime.now(timezone.utc).isoformat()
    manifest[task] = entry
    with MANIFEST_PATH.open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, default=str)
    return entry


def dataset_info(name, source, license_name, rows, features, target, notes=""):
    return {
        "name": name,
        "source": source,
        "license": license_name,
        "rows": int(rows),
        "features": list(features),
        "target": target,
        "notes": notes,
    }
