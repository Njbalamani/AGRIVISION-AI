# Architecture

AgriVision AI is a two-tier web application: a Django REST API with a model-serving layer, and a React single-page application. The backend owns all domain rules, ownership scoping, auditing, and ML inference; the frontend never talks to models or external providers directly.

## System context

```mermaid
flowchart LR
    subgraph Client
        B[Browser<br/>React 18 + TypeScript]
    end

    subgraph Edge
        V[Vite dev server :5173<br/>proxies /api and /media]
    end

    subgraph Backend["Django / DRF :8000"]
        MW[Middleware<br/>CORS, JWT auth, audit]
        API[ViewSets and APIViews]
        PERM[Role permissions and<br/>ownership scoping]
        SVC[Domain services<br/>ML, soil, irrigation, fertilizer, weather]
        REG[ModelRegistry<br/>lru_cache by mtime+size]
        LOG[PredictionLog / AuditLog]
    end

    subgraph Data
        DB[(PostgreSQL<br/>or SQLite fallback)]
        CACHE[(Redis<br/>or in-memory cache)]
        ART[["ML artifacts<br/>joblib / Keras"]]
        MEDIA[["Uploaded media<br/>leaf images, receipts"]]
    end

    subgraph External
        WEATHER[Weather provider<br/>optional API key]
        SMTP[Email backend<br/>console in dev]
    end

    B --> V --> MW --> API
    API --> PERM --> SVC
    SVC --> REG --> ART
    SVC --> DB
    SVC --> MEDIA
    SVC -->|live mode only| WEATHER
    SVC --> LOG --> DB
    API --> CACHE
    API -->|password reset| SMTP
```

In development the SPA is served by Vite on `:5173` and proxies API/media requests to Django on `:8000`. For production, build the frontend (`npm run build`) and serve `frontend/dist` from a static host or reverse proxy, pointing `VITE_API_BASE_URL` at the backend origin.

## Backend layering

```mermaid
flowchart TB
    URL[agrivision/urls.py<br/>route prefixes] --> VIEW[App viewsets / APIViews]
    VIEW --> SER[Serializers<br/>validation + representation]
    VIEW --> PERM[Permission classes<br/>core/permissions.py]
    VIEW --> FILT[django-filter + DRF pagination]
    VIEW --> SVC[Service functions<br/>crop, disease, yield, soil, irrigation, fertilizer, weather]
    SVC --> REG[apps.ml_models.services.ModelRegistry]
    SVC --> MODEL[(ORM models)]
    REG --> MANIFEST[[artifacts/manifest.json]]
    REG --> FILES[["artifacts/**/*.joblib<br/>artifacts/**/*.keras"]]
    VIEW --> AUDIT[AuditMiddleware + signals]
    AUDIT --> MODEL
```

- **`agrivision/`** — settings, root URL composition, WSGI/ASGI entry points, OpenAPI schema.
- **`apps/<domain>/`** — model, serializer, view, URLs, service, and tests for each bounded context.
- **`core/`** — shared base model, exceptions, permissions, image validation, utility helpers, and the test factory module used by every app.
- **`ml_training/`** — reproducible training scripts, feature-engineering pipeline classes, datasets, metrics, reports, and the artifact manifest consumed by the registry.

### Cross-cutting behaviour

| Concern | Implementation |
| --- | --- |
| Authentication | SimpleJWT access/refresh tokens; `Authorization: Bearer` header |
| Authorization | Role permission classes plus per-object ownership checks (`IsOwnerOrPrivileged`) |
| Scoping | Querysets filter by `request.user` for farmers; admins/experts see the wider set; researchers are read-oriented |
| Validation | Serializer-level validation plus shared image checks (content type, size, minimum 64×64 dimensions) |
| Errors | Consistent DRF error payloads; `ModelUnavailableError`/`ExternalServiceError` map to HTTP 503; unknown server errors map to 500 |
| Audit | Middleware records write requests (user, method, path, status, IP, user agent); login failures and successful JWT logins are recorded explicitly |
| Pagination | Page-number pagination on list endpoints (`count`, `next`, `previous`, `results`) |
| Docs | drf-spectacular generates the OpenAPI schema served by Swagger UI and ReDoc |

## ML serving lifecycle

```mermaid
sequenceDiagram
    participant U as Client
    participant A as DRF ViewSet
    participant S as Domain service
    participant R as ModelRegistry
    participant D as Database
    participant F as Artifact file

    U->>A: POST /api/crop-recommendations/
    A->>A: validate payload + farm ownership
    A->>S: predict(features)
    S->>R: load_joblib("CROP_RECOMMENDATION")
    R->>D: select active MLModel
    R->>R: resolve path inside ML_ARTIFACTS_DIR
    alt cache hit (same mtime + size)
        R-->>S: cached pipeline
    else cache miss
        R->>F: joblib.load / keras.load_model
        F-->>R: pipeline/classifier
        R-->>S: model object
    end
    S->>S: run inference + derive explanation
    S->>D: save prediction record + PredictionLog
    S-->>A: result payload
    A-->>U: 201 Created
```

- `sync_ml_models` reads `manifest.json` and upserts versioned `MLModel` rows, activating the newest version per task.
- `ModelRegistry` caches loaded artifacts with `lru_cache` keyed by absolute path, file mtime, and size, so replacing an artifact invalidates the cache without a restart.
- Path traversal is blocked: only artifacts under `settings.ML_ARTIFACTS_DIR` are accepted.
- If no active model exists, the artifact is missing, or TensorFlow is unavailable, prediction endpoints fail closed with HTTP 503 rather than inventing a result.
- Every inference attempt is logged to `PredictionLog` with latency, input/output shape, and success/error state (logging failures never break the request).

## Data and storage

- **Relational store** holds users, farms, crop history, predictions, soil/weather snapshots, finance records, model registry, notifications, and audit events.
- **Media store** holds uploaded leaf images, soil reports, and receipts. Upload paths are namespaced by user/date through `core.utils.image_upload_path`.
- **Artifacts** are large binary files under `ml_training/artifacts`; they are referenced by relative path in the registry and are not served as public media.
- **Cache/queue** uses Redis when `REDIS_URL` is set; otherwise Django's local-memory cache and eager Celery keep the demo self-contained.

## Role model

| Role | Typical capabilities |
| --- | --- |
| `SUPER_ADMIN` | Full platform administration, user management, model activation, audit access |
| `AGRICULTURAL_ADMIN` | Administrative data access, user management, model/audit access, broad farm visibility |
| `AGRICULTURAL_EXPERT` | Privileged agronomy read/write across farms and disease reference data |
| `FARMER` | Own profile, farms, predictions, soil/weather/irrigation/fertilizer, finance, notifications |
| `RESEARCHER` | Read-oriented access; cannot mutate farm records or administrative resources |

## External integrations and fallbacks

- **Weather** — calls `WEATHER_API_BASE_URL` with `WEATHER_API_KEY` when sample mode is off. In sample mode (the default here), deterministic sample snapshots are generated and flagged `is_sample_data=True` with `data_status="Sample data"`.
- **Email** — console backend in development; configure SMTP for real password-reset delivery.
- **PostgreSQL/Redis** — production targets selected by environment variables. Local verification used SQLite and in-memory cache because neither service was available on the verification machine.

## Testing architecture

- `core/testing.py` provides user/farmer/farm factories, force-authenticated clients, pagination helpers, and the shared demo password.
- Prediction tests call `sync_ml_models` once per class and exercise the **real** joblib/Keras artifacts in-process.
- Disease tests override `MEDIA_ROOT` to a temporary directory, use generated images, and validate the 64×64 minimum.
- Tests assert ownership scoping, role denials, validation errors, sample-data flags, and persistence side effects.
- Current suite: 90 tests, all passing.

## Operational notes and limitations

- Run `manage.py check --deploy` and switch `DJANGO_DEBUG=False` plus strong secrets/hosts before production.
- Serve media/static through a reverse proxy or object store; Django's `static()` helper is only active with `DEBUG=True`.
- The Vite production bundle is a single ~807 KB chunk; add route-level code splitting before large-scale deployment.
- Disease detection is a 15-class benchmark model on lab-style images, not a field diagnostic tool.
- PostgreSQL and Redis code paths are configured but were not executed against live servers during this build.
