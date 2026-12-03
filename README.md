# ðŸŒ± AgriVision AI

### AI-powered farm intelligence for crop selection, disease screening, yield forecasting, and farm finance

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.1-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![DRF](https://img.shields.io/badge/DRF-3.15-A30000)](https://www.django-rest-framework.org/)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![TensorFlow](https://img.shields.io/badge/TensorFlow-2.18-FF6F00?logo=tensorflow&logoColor=white)](https://www.tensorflow.org/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-1.6-F7931E?logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-2E8B57.svg)](LICENSE)

**AgriVision AI** is a full-stack agricultural decision-support platform. It unifies farm records, soil and weather context, farm finance, and three trained machine-learning models inside a secure, role-aware workspace.

> âš ï¸ **Decision support only.** Crop, disease, yield, fertilizer, and irrigation outputs are estimates. Always confirm agronomic, pesticide, and financial decisions with a qualified local professional.

---

## ðŸ“‘ Table of Contents

- [Why AgriVision AI](#-why-agrivision-ai)
- [Feature Highlights](#-feature-highlights)
- [System Architecture](#-system-architecture)
- [Prediction Flow](#-prediction-flow)
- [Data Model](#-data-model)
- [Tech Stack](#-tech-stack)
- [Machine Learning Models](#-machine-learning-models)
- [Project Structure](#-project-structure)
- [Requirements](#-requirements)
- [Installation](#-installation)
- [Configuration](#-configuration)
- [Running the Application](#-running-the-application)
- [Demo Accounts](#-demo-accounts)
- [API Reference](#-api-reference)
- [Testing](#-testing)
- [Deployment Notes](#-deployment-notes)
- [Known Limitations](#-known-limitations)
- [Documentation](#-documentation)
- [Author](#-author)
- [License](#-license)

---

## ðŸš€ Why AgriVision AI

Small and mid-sized farms make high-stakes decisions with fragmented data: soil reports in one place, weather in another, expenses in a notebook, and disease advice from scattered sources. AgriVision AI brings those signals together and turns them into explainable, auditable recommendations.

| Challenge | AgriVision AI response |
| --- | --- |
| Which crop fits this soil and climate? | 22-class crop recommendation with confidence and top alternatives |
| Is this leaf diseased? | MobileNetV2 leaf screening across 15 pepper/potato/tomato classes |
| How much yield should I expect? | Chronological yield regression with intervals and actual-yield tracking |
| Is my soil deficient? | Soil assessment plus fertilizer guidance and application history |
| When and how much should I irrigate? | Water-requirement estimates, schedules, and usage tracking |
| Where is my money going? | Expense/revenue ledger, category breakdowns, profit summaries |
| Can I trust the system? | JWT auth, role scoping, audit logs, prediction logs, model registry |

---

## âœ¨ Feature Highlights

- ðŸŒ¾ **Farm & farmer management** â€” profiles, farms, crop history, ownership scoping.
- ðŸ§  **Model registry** â€” versioned models, active-model switching, prediction logs, training runs.
- ðŸƒ **Crop advisor** â€” soil/climate inputs to ranked crop recommendations.
- ðŸ”¬ **Disease scan** â€” uploaded leaf image to class, confidence, and guidance.
- ðŸ“ˆ **Yield forecast** â€” regression with confidence band and historical actuals.
- ðŸ§ª **Soil & nutrition** â€” pH/NPK assessment, deficiencies, fertilizer support.
- ðŸ’§ **Irrigation planner** â€” ETâ‚€-based water requirement, schedule, usage summary.
- ðŸŒ¦ï¸ **Weather snapshots** â€” live provider mode or clearly labelled sample mode.
- ðŸ’° **Farm finance** â€” expenses, revenues, seasonal and category summaries.
- ðŸ“Š **Analytics dashboard** â€” role-scoped farm, financial, and platform metrics.
- ðŸ”” **Notifications** â€” unread counts, mark-read, administrative broadcast.
- ðŸ›¡ï¸ **Governance** â€” login activity, audit middleware, OpenAPI docs, RBAC.

---

## ðŸ—ï¸ System Architecture

```mermaid
flowchart LR
    subgraph Client["Client"]
        B["React 18 + TypeScript SPA"]
    end

    subgraph Edge["Development Edge"]
        V["Vite :5173<br/>/api and /media proxy"]
    end

    subgraph Backend["Django REST API :8000"]
        MW["Middleware<br/>CORS Â· JWT Â· Audit"]
        API["ViewSets & APIViews"]
        PERM["Role permissions<br/>ownership scoping"]
        SVC["Domain services<br/>crop Â· disease Â· yield Â· soil<br/>irrigation Â· fertilizer Â· weather"]
        REG["ModelRegistry<br/>mtime-aware cache"]
    end

    subgraph Data["Data Layer"]
        DB[("PostgreSQL<br/>SQLite fallback")]
        CACHE[("Redis<br/>in-memory fallback")]
        ART[["Trained artifacts<br/>joblib Â· Keras"]]
        MEDIA[["Uploaded media"]]
    end

    subgraph External["External Services"]
        W["Weather provider<br/>optional"]
        MAIL["Email backend"]
    end

    B --> V --> MW --> API
    API --> PERM --> SVC
    SVC --> REG --> ART
    SVC --> DB
    SVC --> MEDIA
    SVC -->|live mode| W
    API --> CACHE
    API -->|password reset| MAIL
```

**Key architectural rules**

- The frontend never calls models or external APIs directly.
- Every prediction endpoint validates ownership and role before inference.
- Models fail closed with HTTP 503 if an artifact is missing â€” no fabricated results.
- Prediction attempts and write requests are logged for audit and monitoring.

---

## ðŸ”„ Prediction Flow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as React SPA
    participant API as Django REST API
    participant Svc as Domain Service
    participant Reg as ModelRegistry
    participant DB as Database
    participant Art as Artifact Store

    User->>UI: Submit prediction
    UI->>API: POST /api/... with JWT
    API->>API: Validate payload + role + farm ownership
    API->>Svc: Run inference
    Svc->>Reg: Load active model for task
    Reg->>DB: Resolve ACTIVE MLModel
    Reg->>Art: Load joblib / Keras (cached by mtime+size)
    Art-->>Reg: Model object
    Reg-->>Svc: Model + metadata
    Svc->>DB: Save prediction + PredictionLog
    Svc-->>API: Result payload
    API-->>UI: 201 Created (JSON)
    UI-->>User: Explainable result
```

---

## ðŸ—ƒï¸ Data Model

```mermaid
erDiagram
    USER ||--o| FARMER_PROFILE : has
    USER ||--o{ USER_ACTIVITY : generates
    USER ||--o{ NOTIFICATION : receives
    USER ||--o{ AUDIT_LOG : performs
    FARMER_PROFILE ||--o{ FARM : owns
    FARM ||--o{ CROP_HISTORY : records
    CROP ||--o{ CROP_HISTORY : listed_in
    ML_MODEL ||--o{ PREDICTION_LOG : logs
    ML_MODEL ||--o{ CROP_RECOMMENDATION : serves
    ML_MODEL ||--o{ DISEASE_DETECTION : serves
    ML_MODEL ||--o{ YIELD_PREDICTION : serves
    USER ||--o{ CROP_RECOMMENDATION : requests
    FARM ||--o{ CROP_RECOMMENDATION : scopes
    USER ||--o{ DISEASE_DETECTION : requests
    FARM ||--o{ DISEASE_DETECTION : scopes
    USER ||--o{ YIELD_PREDICTION : requests
    FARM ||--o{ YIELD_PREDICTION : scopes
    USER ||--o{ SOIL_TEST : submits
    FARM ||--o{ SOIL_TEST : has
    SOIL_TEST ||--o{ FERTILIZER_RECOMMENDATION : informs
    USER ||--o{ WEATHER_SNAPSHOT : requests
    FARM ||--o{ WEATHER_SNAPSHOT : has
    USER ||--o{ IRRIGATION_RECOMMENDATION : requests
    FARM ||--o{ IRRIGATION_RECOMMENDATION : has
    USER ||--o{ EXPENSE : records
    USER ||--o{ REVENUE : records
```

The complete entity-relationship diagram with all fields is in **[docs/ER_DIAGRAM.md](Agri-vision-AI/docs/ER_DIAGRAM.md)**.

---

## ðŸ§° Tech Stack

| Layer | Technologies |
| --- | --- |
| **Backend** | Django 5.1, Django REST Framework 3.15, SimpleJWT, drf-spectacular, django-filter |
| **Database** | PostgreSQL (psycopg 3) in production; SQLite fallback for local/demo |
| **Cache / Queue** | Redis + Celery when configured; in-memory cache + eager Celery fallback |
| **ML** | scikit-learn 1.6, pandas, NumPy, joblib, TensorFlow 2.18 / Keras, Pillow, OpenCV |
| **Frontend** | React 18, TypeScript, Vite 6, React Router, Recharts, Axios, lucide-react |
| **Docs** | OpenAPI / Swagger UI / ReDoc, Mermaid diagrams |
| **Quality** | 90 Django tests, TypeScript strict build, ESLint-ready Vite setup |

---

## ðŸ¤– Machine Learning Models

Artifacts are registered from `backend/ml_training/artifacts/manifest.json` and loaded by the model registry.

| Task | Algorithm | Classes / target | Headline metrics | Dataset |
| --- | --- | --- | --- | --- |
| **Crop recommendation** | Extra Trees | 22 crops | Accuracy **0.9932**, macro F1 **0.9932** | Crop Recommendation (2,200 rows) |
| **Disease detection** | MobileNetV2 transfer learning | 15 leaf classes | Accuracy **0.8745**, loss **0.3801** | PlantVillage 15-class (18,576 images) |
| **Yield prediction** | Random Forest | tonnes/hectare | RÂ² **0.9560**, MAE **11.98**, MAPE **24.57%** | Crop Yield + Soil + Weather (19,577 rows) |

```mermaid
flowchart LR
    A["Raw datasets"] --> B["Reproducible training scripts<br/>ml_training/scripts"]
    B --> C["Feature engineering<br/>pipelines.py"]
    C --> D["Model selection<br/>cross-validation"]
    D --> E["Artifacts<br/>joblib / Keras"]
    D --> F["Metrics + reports<br/>confusion matrices"]
    E --> G["manifest.json"]
    G --> H["sync_ml_models"]
    H --> I["MLModel registry"]
    I --> J["Active model serving"]
```

**Integrity safeguards**

- Crop/yield preprocessing is fitted only on training splits.
- Yield uses a **chronological** split (train â‰¤ 2018, test 2019â€“2020) and prior-year expanding means to prevent leakage.
- Disease detection is a lab-image benchmark and is **not field-validated**.
- Missing or unloadable artifacts return HTTP 503; no prediction is invented.

Full provenance, licenses, confusion matrices, and limitations: **[docs/DATASETS.md](Agri-vision-AI/docs/DATASETS.md)**.

---

## ðŸ“‚ Project Structure

```text
AGRIVISION-AI/
â””â”€â”€ Agri-vision-AI/
    â”œâ”€â”€ backend/
    â”‚   â”œâ”€â”€ agrivision/              # settings, URLs, WSGI/ASGI
    â”‚   â”œâ”€â”€ apps/                    # 16 domain apps
    â”‚   â”‚   â”œâ”€â”€ accounts/            # users, JWT auth, activity
    â”‚   â”‚   â”œâ”€â”€ farmers/             # farmer profiles
    â”‚   â”‚   â”œâ”€â”€ farms/               # farms, crop history
    â”‚   â”‚   â”œâ”€â”€ crops/               # crop catalogue
    â”‚   â”‚   â”œâ”€â”€ crop_recommendation/ # crop advisor + tests
    â”‚   â”‚   â”œâ”€â”€ disease_detection/   # leaf screening + tests
    â”‚   â”‚   â”œâ”€â”€ yield_prediction/    # yield forecast + tests
    â”‚   â”‚   â”œâ”€â”€ soil_analysis/       # soil tests + tests
    â”‚   â”‚   â”œâ”€â”€ weather/             # snapshots + tests
    â”‚   â”‚   â”œâ”€â”€ irrigation/          # water planning + tests
    â”‚   â”‚   â”œâ”€â”€ fertilizer/          # nutrition + tests
    â”‚   â”‚   â”œâ”€â”€ expenses/            # finance + tests
    â”‚   â”‚   â”œâ”€â”€ analytics/           # dashboards + tests
    â”‚   â”‚   â”œâ”€â”€ ml_models/           # registry + tests
    â”‚   â”‚   â”œâ”€â”€ notifications/       # alerts
    â”‚   â”‚   â””â”€â”€ audit/               # audit trail + tests
    â”‚   â”œâ”€â”€ core/                    # shared models, permissions, testing helpers
    â”‚   â”œâ”€â”€ ml_training/
    â”‚   â”‚   â”œâ”€â”€ artifacts/           # trained models + manifest (Git LFS)
    â”‚   â”‚   â”œâ”€â”€ data/                # training datasets
    â”‚   â”‚   â”œâ”€â”€ reports/             # metrics, confusion matrices
    â”‚   â”‚   â””â”€â”€ scripts/             # training/preparation entry points
    â”‚   â”œâ”€â”€ manage.py
    â”‚   â””â”€â”€ db.sqlite3               # local database (gitignored)
    â”œâ”€â”€ frontend/
    â”‚   â”œâ”€â”€ src/                     # pages, components, context, API client
    â”‚   â”œâ”€â”€ public/
    â”‚   â””â”€â”€ vite.config.ts
    â”œâ”€â”€ docs/
    â”‚   â”œâ”€â”€ ARCHITECTURE.md
    â”‚   â”œâ”€â”€ DATASETS.md
    â”‚   â””â”€â”€ ER_DIAGRAM.md
    â”œâ”€â”€ .env.example
    â”œâ”€â”€ requirements.txt
    â”œâ”€â”€ LICENSE
    â””â”€â”€ README.md
```

---

## âœ… Requirements

| Tool | Version | Check |
| --- | --- | --- |
| Python | 3.11+ (verified 3.12.10) | `python --version` |
| pip | Latest | `python -m pip --version` |
| Node.js | 18+ (verified 24) | `node --version` |
| npm | 9+ (verified 11) | `npm --version` |
| Git | Any recent | `git --version` |
| Git LFS | 3.x | `git lfs version` |
| PostgreSQL | 13+ (optional locally) | `psql --version` |
| Redis | 6+ (optional locally) | `redis-server --version` |

---

## âš™ï¸ Installation

### 1. Clone the repository

```bash
git clone https://github.com/Njbalamani/AGRIVISION-AI.git
cd AGRIVISION-AI/Agri-vision-AI
```

If the trained artifacts are stored with Git LFS:

```bash
git lfs install
git lfs pull
```

### 2. Backend setup

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

Copy-Item .env.example .env   # then edit values
cd backend
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py sync_ml_models
..\.venv\Scripts\python.exe manage.py seed_demo_data
```

**Linux / macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt

cp .env.example .env
cd backend
python manage.py migrate
python manage.py sync_ml_models
python manage.py seed_demo_data
```

> On Windows, if `npm.ps1` is blocked by execution policy, use `npm.cmd` or `cmd /c npm`.

### 3. Frontend setup

```bash
cd frontend
npm install
```

### 4. Optional services

**PostgreSQL**

```sql
CREATE DATABASE agrivision;
CREATE USER agrivision WITH PASSWORD 'change-me';
GRANT ALL PRIVILEGES ON DATABASE agrivision TO agrivision;
```

Then set `DB_ENGINE=postgresql` and the `DB_*` variables in `.env`.

**Redis / Celery**

```bash
# Example with Docker
docker run -d --name agrivision-redis -p 6379:6379 redis:7
```

Then set `REDIS_URL=redis://127.0.0.1:6379/0` and `CELERY_TASK_ALWAYS_EAGER=False`.

---

## ðŸ”§ Configuration

Settings load `D:\...\Agri-vision-AI\.env` via `python-dotenv`. The repository also runs with defaults (SQLite + sample weather + eager Celery).

| Variable | Default | Purpose |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | dev fallback | **Set a strong secret in production** |
| `DJANGO_DEBUG` | `True` | Disable in production |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost,testserver` | Host allow-list |
| `CORS_ALLOWED_ORIGINS` | Vite origins | Frontend origins |
| `CSRF_TRUSTED_ORIGINS` | Vite origins | CSRF trusted origins |
| `DB_ENGINE` | `sqlite` | `sqlite` or `postgresql` |
| `DB_NAME` / `DB_USER` / `DB_PASSWORD` / `DB_HOST` / `DB_PORT` | â€” | PostgreSQL connection |
| `REDIS_URL` | empty | Enables Redis cache |
| `CELERY_TASK_ALWAYS_EAGER` | `True` | Inline task execution |
| `WEATHER_API_KEY` | empty | Live weather provider |
| `WEATHER_SAMPLE_MODE` | `True` | Clearly labelled sample data |
| `EMAIL_BACKEND` | console | Password-reset email |
| `MODEL_MAX_UPLOAD_MB` | `8` | Upload limit |
| `JWT_ACCESS_MINUTES` / `JWT_REFRESH_DAYS` | `60` / `7` | Token lifetimes |

---

## â–¶ï¸ Running the Application

### Backend

```powershell
cd backend
..\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

- API: `http://127.0.0.1:8000`
- Health: `http://127.0.0.1:8000/api/health/`
- Swagger UI: `http://127.0.0.1:8000/api/docs/`
- ReDoc: `http://127.0.0.1:8000/api/redoc/`

### Frontend

```powershell
cd frontend
npm.cmd run dev
```

Open **http://localhost:5173**. Vite proxies `/api` and `/media` to Django on port 8000.

### Production build

```powershell
cd frontend
npm.cmd run build
```

Serve `frontend/dist` behind a static host or reverse proxy and set `VITE_API_BASE_URL` to the API origin.

---

## ðŸ‘¤ Demo Accounts

Seeded by `seed_demo_data`. Password for every demo user: **`AgriVision123!`**

| Username | Role | Scope |
| --- | --- | --- |
| `superadmin` | Super Admin | Full platform |
| `agriadmin` | Agricultural Administrator | Admin operations |
| `expert` | Agricultural Expert | Privileged agronomy |
| `farmer` | Farmer | Own farms and data |
| `researcher` | Researcher | Read-oriented access |

---

## ðŸ”Œ API Reference

Authenticated routes require `Authorization: Bearer <access_token>`.

```http
POST /api/auth/login/
Content-Type: application/json

{"username": "farmer", "password": "AgriVision123!"}
```

| Area | Endpoints |
| --- | --- |
| **Auth** | `/api/auth/register/`, `/api/auth/login/`, `/api/auth/token/refresh/`, `/api/auth/profile/`, `/api/auth/password-reset/`, `/api/auth/password-reset/confirm/`, `/api/auth/activity/`, `/api/auth/users/` |
| **Farmers & farms** | `/api/farmers/`, `/api/farmers/me/`, `/api/farms/`, `/api/farms/{id}/dashboard/`, `/api/crop-history/` |
| **Crops** | `/api/crops/` |
| **Crop advisor** | `/api/crop-recommendations/`, `/api/crop-recommendations/stats/` |
| **Disease** | `/api/disease-detections/`, `/api/disease-detections/stats/`, `/api/disease-info/` |
| **Yield** | `/api/yield-predictions/`, `/api/yield-predictions/stats/`, `/api/actual-yields/` |
| **Soil** | `/api/soil-tests/`, `/api/soil-tests/latest/?farm={id}` |
| **Weather** | `/api/weather-snapshots/`, `/api/weather-snapshots/refresh/`, `/api/weather-snapshots/latest/?farm={id}` |
| **Irrigation** | `/api/irrigation-recommendations/`, `/api/water-usage/`, `/api/water-usage/summary/` |
| **Fertilizer** | `/api/fertilizer-recommendations/`, `/api/fertilizer-applications/` |
| **Finance** | `/api/expenses/`, `/api/expenses/summary/`, `/api/revenues/` |
| **Analytics** | `/api/analytics/dashboard/`, `/api/analytics/farm-performance/` |
| **Models** | `/api/ml-models/`, `/api/ml-models/active/`, `/api/ml-models/summary/`, `/api/ml-models/{id}/activate/`, `/api/training-runs/`, `/api/prediction-logs/` |
| **Notifications** | `/api/notifications/`, `/api/notifications/unread_count/`, `/api/notifications/{id}/mark_read/`, `/api/notifications/mark_all_read/`, `/api/notifications/broadcast/` |
| **Audit** | `/api/audit-logs/` (administrators only) |

List endpoints are paginated (`count`, `next`, `previous`, `results`). Full interactive documentation is available at `/api/docs/`.

---

## ðŸ§ª Testing

```powershell
cd backend
..\.venv\Scripts\python.exe manage.py test
```

**Verified result:** 90 tests passing (`Ran 90 tests ... OK`).

The suite covers authentication, JWT activity, role-based access, ownership scoping, real crop/disease/yield inference, validation failures, soil/fertilizer/irrigation logic, finance summaries, analytics scoping, model registry permissions, audit access, and notification/weather flows. It runs against real artifacts and takes ~2â€“3 minutes because TensorFlow loads the disease model.

```powershell
# Focused runs
..\.venv\Scripts\python.exe manage.py test apps.crop_recommendation apps.disease_detection apps.yield_prediction
```

---

## ðŸš¢ Deployment Notes

```mermaid
flowchart TB
    GH["GitHub repository"] --> CI["Build & test"]
    CI --> BE["Django app server<br/>gunicorn / uvicorn"]
    CI --> FE["Static frontend<br/>dist/"]
    BE --> PG[("PostgreSQL")]
    BE --> R[("Redis")]
    BE --> ART[["Model artifacts"]]
    FE --> CDN["Static host / CDN"]
    CDN --> Users["Users"]
    BE --> Users
```

**Production checklist**

- [ ] Set a strong `DJANGO_SECRET_KEY` and `DJANGO_DEBUG=False`.
- [ ] Configure `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, and `CSRF_TRUSTED_ORIGINS`.
- [ ] Provision PostgreSQL and run migrations.
- [ ] Configure Redis and a real Celery worker if background tasks are needed.
- [ ] Run `sync_ml_models` and verify active models.
- [ ] Serve media/static through a reverse proxy or object store.
- [ ] Put the API behind HTTPS and a reverse proxy (Nginx/Caddy).
- [ ] Configure a real email backend for password resets.
- [ ] Add route-level code splitting before scaling the SPA.

> The current GitHub repository is a source deployment. GitHub Pages cannot host the Django/ML backend; use a Python-capable host for the API and a static host for the built frontend.

---

## âš ï¸ Known Limitations

- **PostgreSQL and Redis were not available** on the build machine, so runtime verification used SQLite and in-memory/eager fallbacks. Both production paths are implemented but not live-tested here.
- **Weather defaults to sample mode** and is explicitly flagged in responses.
- **Disease detection covers 15 pepper/potato/tomato classes** and is not field-validated.
- **Yield MAPE is ~24.6%** â€” use intervals and errors as guidance, not guarantees.
- The frontend bundle is a single ~807 KB chunk; code-splitting is a future optimization.
- Large model artifacts are stored with **Git LFS**; clone with `git lfs pull`.

---

## ðŸ“š Documentation

| Document | Contents |
| --- | --- |
| [docs/ARCHITECTURE.md](Agri-vision-AI/docs/ARCHITECTURE.md) | System context, backend layering, ML serving lifecycle, roles, operations |
| [docs/ER_DIAGRAM.md](Agri-vision-AI/docs/ER_DIAGRAM.md) | Complete entity-relationship diagram with field-level detail |
| [docs/DATASETS.md](Agri-vision-AI/docs/DATASETS.md) | Dataset sources, licenses, splits, metrics, reproduction commands |

---

## ðŸ‘¨â€ðŸ’» Author

**N J Bala Manikantan**

- GitHub: [@Njbalamani](https://github.com/Njbalamani)
- Repository: [AGRIVISION-AI](https://github.com/Njbalamani/AGRIVISION-AI)

---

## ðŸ“„ License

This project is licensed under the **MIT License**.

```text
MIT License

Copyright (c) 2026 N J Bala Manikantan

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

> Dataset licenses differ from the code license. Review [docs/DATASETS.md](Agri-vision-AI/docs/DATASETS.md) before redistributing datasets or derived artifacts.

---

<p align="center">
  <strong>AgriVision AI</strong> â€” clearer decisions, healthier fields, stronger seasons.
</p>
