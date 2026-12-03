# Datasets, models, and provenance

AgriVision AI ships with three trained model artifacts and the training code that produced them. This page records exactly which datasets were used, how they were split, what metrics were achieved, and what must be checked before redistribution.

> The model binaries under `backend/ml_training/artifacts/` are the real trained artifacts used by the API and by the automated tests. No prediction is hard-coded or mocked.

## Summary

| Task | Dataset | Rows / images used | Split strategy | Selected model | Headline metric |
| --- | --- | --- | --- | --- | --- |
| Crop recommendation | Crop Recommendation Dataset | 2,200 rows (1,760 train / 440 test) | Stratified 80/20 | Extra Trees | Accuracy 0.9932, macro F1 0.9932 |
| Yield prediction | Crop Yield Data with Soil and Weather | 19,577 rows (18,474 train / 1,103 test) | Chronological: train ≤ 2018, test 2019–2020 | Random Forest regressor | R² 0.9560, MAE 11.98, MAPE 24.57% |
| Disease detection | PlantVillage 15-class Kaggle mirror | 18,576 images (16,512 train / 2,064 test) | Dataset-provided train/validation/test folders | MobileNetV2 transfer learning | Accuracy 0.8745, loss 0.3801 |

## 1. Crop recommendation

- **Task:** classify the most suitable crop from soil and climate features.
- **Features:** `N`, `P`, `K`, `temperature`, `humidity`, `ph`, `rainfall`.
- **Target:** `label` (22 crop classes).
- **Source:** [Crop Recommendation dataset CSV](https://raw.githubusercontent.com/AbhishekKandoi/Crop-Yield-Prediction-based-on-Indian-Agriculture/main/Crop%20Recommendation%20dataset.csv).
- **Local file:** `backend/ml_training/data/crop_recommendation.csv` (2,200 rows).
- **License:** the source repository does not state a single explicit license; the dataset is widely redistributed for educational/research use. **Verify licensing before redistribution.**
- **Split:** stratified train/test (80/20). Preprocessing is fitted only on the training split.
- **Engineered features:** the pipeline adds `npk_total`, `climate_index`, `rainfall_per_temp`, and `n_to_p_ratio` inside a scikit-learn transformer, so the same transforms apply at inference.

**Model comparison (5-fold CV macro F1 / test accuracy):**

| Model | CV macro F1 | Test accuracy | Test macro F1 |
| --- | --- | --- | --- |
| Extra Trees (selected) | 0.9915 ± 0.0048 | 0.9932 | 0.9932 |
| Random Forest | 0.9909 ± 0.0064 | 0.9909 | 0.9909 |
| Hist Gradient Boosting | 0.9881 ± 0.0064 | 0.9750 | 0.9749 |
| RBF SVC | 0.9823 ± 0.0081 | 0.9909 | 0.9909 |
| Logistic Regression | 0.9703 ± 0.0069 | 0.9773 | 0.9771 |

Classes: Apple, Banana, Blackgram, Chickpea, Coconut, Coffee, Cotton, Grapes, Jute, Kidneybeans, Lentil, Maize, Mango, Mothbeans, Mungbean, Muskmelon, Orange, Papaya, Pigeonpeas, Pomegranate, Rice, Watermelon.

**Report files:** `artifacts/crop_recommendation/metrics.json`, `classes.json`, `reports/crop_recommendation/confusion_matrix.png`, `reports/crop_recommendation/model_comparison.png`.

## 2. Yield prediction

- **Task:** regress crop yield (tonnes/hectare) from agronomic and weather context.
- **Features:** `crop`, `year`, `season`, `state`, `area`, `fertilizer`, `pesticide`, `rainfall`, `temperature`, `humidity`, `nitrogen`, `phosphorus`, `potassium`, `soil_ph`, `historical_yield`.
- **Target:** `yield`.
- **Source:** [Crop Yield Data with Soil and Weather (Kaggle)](https://www.kaggle.com/datasets/anshumish/crop-yield-data-with-soil-and-weather-dataset).
- **License:** **CC0: Public Domain** as declared by the Kaggle dataset.
- **Local files:** `backend/ml_training/data/yield_dataset/crop_yield.csv`, `state_soil_data.csv`, `state_weather_data_1997_2020.csv`; original archive `crop_yield_soil_weather.zip`.
- **Split:** **chronological** — training rows through 2018, test rows 2019–2020. This is intentionally stricter than a random split.
- **Leakage control:** `historical_yield` is built from prior-year expanding means only, never the current or future year. Preprocessing is fitted on the training split.
- **Total rows:** 19,577 (18,474 train / 1,103 test).

**Metrics:** R² **0.95597**, MAE **11.98**, RMSE **177.85**, MAPE **24.57%**. Residual p10/p90 are −0.383 / 1.104 with standard deviation 177.85.

**Model comparison (5-fold CV R² / test R²):**

| Model | CV R² | Test R² | Test MAE | Test RMSE |
| --- | --- | --- | --- | --- |
| Random Forest (selected) | 0.9517 ± 0.0377 | 0.9560 | 11.98 | 177.85 |
| Gradient Boosting | 0.9443 ± 0.0459 | 0.9396 | 13.93 | 208.34 |
| Extra Trees | 0.9403 ± 0.0424 | 0.9676 | 10.47 | 152.51 |
| Hist Gradient Boosting | 0.8980 ± 0.0462 | 0.9849 | 7.19 | 104.02 |
| Ridge Regression | 0.9016 ± 0.0279 | 0.8697 | 23.17 | 306.01 |

The selection artefact records Random Forest as the chosen model (matched CV behaviour and calibrated residual spread for the interval estimate). The service exposes `confidence_low` / `confidence_high` derived from the residual distribution; these widen when `historical_yield` is unknown and the imputer supplies a neutral value.

**Report files:** `artifacts/yield_prediction/metrics.json`, `reports/yield_prediction/actual_vs_predicted.png`, `model_comparison.png`, `sample_actual_vs_predicted.json`.

## 3. Disease detection

- **Task:** classify a leaf image into one of 15 pepper, potato, and tomato classes.
- **Input:** RGB leaf image, resized to 128×128. The Keras model includes its own rescaling layer, so callers pass raw 0–255 pixel values.
- **Source:** PlantVillage 15-class Kaggle mirror: `https://www.kaggle.com/api/v1/datasets/download/moazeldsokyx/plantvillage`.
- **Original license:** PlantVillage is **CC BY-SA 3.0**. The Kaggle mirror used here declares CC0. **Verify attribution/share-alike obligations before redistribution.**
- **Local dataset directory:** not retained in this workspace (`backend/ml_training/data/plantvillage/` is gitignored). Regenerate it with `prepare_disease_dataset.py` before retraining. The trained artifact itself is present.
- **Split:** the dataset's own `train` / `validation` / `test` folders; no images are shared across splits in this distribution.
- **Counts:** 16,512 training images, 2,064 test images.
- **Training:** MobileNetV2 transfer learning, 3 epochs, image size 128, batch size 32, seed 42.

**Metrics:** test accuracy **0.8745**, test loss **0.3801**.

**Per-class highlights / weaknesses:**

- Strong: healthy pepper (F1 0.958), potato early blight (0.953), tomato yellow-leaf curl virus (0.963), bacterial spot (0.879).
- Weaker: tomato early blight (F1 0.562, recall 0.410), tomato mosaic virus (0.746), target spot (0.766).
- Classes: Pepper bell bacterial spot / healthy; Potato early blight / late blight / healthy; Tomato bacterial spot, early blight, late blight, leaf mold, Septoria leaf spot, spider mites, target spot, yellow-leaf curl virus, mosaic virus, healthy.

**Caveats:** PlantVillage images are lab-style and class-balanced. Real field photos have different lighting, backgrounds, occlusion, and disease stages. This model is a screening aid, **not a field-validated diagnosis**, and it only covers 15 pepper/potato/tomato classes.

**Report files:** `artifacts/disease_detection/metrics.json`, `class_names.json`, `reports/disease_detection/confusion_matrix.png`, `training_accuracy.png`, `training_history.csv`.

## Artifact manifest and registry

`backend/ml_training/artifacts/manifest.json` is the single source of truth for:

- model name, version, task, algorithm;
- artifact and metrics filenames;
- feature and class lists;
- dataset metadata (name, source, license, rows);
- training timestamp.

`python manage.py sync_ml_models` upserts these records into the `MLModel` table and activates the newest version per task. The API loads only ACTIVE models via `ModelRegistry`, validating that the resolved path stays inside `ML_ARTIFACTS_DIR`.

Large binaries (`*.joblib`, `*.keras`, `*.h5`) are intentionally kept out of source control patterns where configured. On a fresh checkout, either copy the provided artifacts into `backend/ml_training/artifacts/` or retrain them locally; missing artifacts yield HTTP 503 rather than fabricated predictions.

## Reproducing training

```powershell
cd D:\AgriVisionAI\backend
..\.venv\Scripts\python.exe -m ml_training.scripts.train_crop_recommendation
..\.venv\Scripts\python.exe -m ml_training.scripts.train_yield_prediction

# Optional: fetch/extract the disease dataset first
..\.venv\Scripts\python.exe -m ml_training.scripts.prepare_disease_dataset
..\.venv\Scripts\python.exe -m ml_training.scripts.train_disease_detection --epochs 3 --image-size 128

..\.venv\Scripts\python.exe manage.py sync_ml_models
```

Each script rewrites its metrics JSON, updates the manifest, regenerates report images, and writes the artifact into the task subdirectory. These commands are the only supported way to regenerate metrics; the values in this document come from the artifacts currently on disk.

## Ethics and responsible use

- Do not present model output as a guarantee of yield, diagnosis, or treatment success.
- Always surface the sample-data flag for weather and the decision-support disclaimer for disease, fertilizer, and irrigation.
- Re-validate on local field data before operational deployment.
- Respect dataset licenses and attribution when redistributing data or derived artifacts.
