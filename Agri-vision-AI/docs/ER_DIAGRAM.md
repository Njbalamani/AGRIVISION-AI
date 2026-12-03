# Entity-Relationship Diagram

The diagram below reflects the Django models as implemented. Every concrete model inherits the abstract `TimeStampedModel`, which contributes `created_at` and `updated_at`; those columns are omitted from most entities for readability, and `id` is the implicit primary key throughout.

```mermaid
erDiagram
    USER {
        int id PK
        string username
        string email
        string password
        string first_name
        string last_name
        string role
        string phone
        string district
        string state
        string country
        bool is_verified
        bool is_active
        datetime date_joined
        datetime updated_at
    }

    USER_ACTIVITY {
        int id PK
        int user_id FK
        string activity_type
        string description
        string ip_address
        string user_agent
        json metadata
        datetime created_at
    }

    FARMER_PROFILE {
        int id PK
        int user_id FK
        string full_name
        date date_of_birth
        string gender
        string phone
        string village
        string district
        string state
        string country
        string address
        int experience_years
        string primary_crop
        text bio
        bool is_verified
    }

    FARM {
        int id PK
        int owner_id FK
        string name
        string location_name
        decimal latitude
        decimal longitude
        decimal area_hectares
        string soil_type
        string irrigation_type
        string water_source
        string ownership_type
        date established_date
        bool is_active
        text notes
    }

    CROP {
        int id PK
        string name
        string scientific_name
        string category
        string season
        int duration_days
        float ideal_temperature_min
        float ideal_temperature_max
        float ideal_rainfall_min
        float ideal_rainfall_max
        float ideal_ph_min
        float ideal_ph_max
        float nitrogen_requirement
        float phosphorus_requirement
        float potassium_requirement
        float water_requirement_mm
        text description
        bool is_active
    }

    CROP_HISTORY {
        int id PK
        int farm_id FK
        int crop_id FK
        string season
        int year
        decimal area_hectares
        decimal yield_amount
        decimal production_amount
        text notes
    }

    ML_MODEL {
        int id PK
        string name
        string version
        string task
        string algorithm
        string artifact_path
        string preprocessor_path
        string label_encoder_path
        json metrics
        json dataset_info
        json features
        json metadata
        string status
        bool is_active
        datetime trained_at
        text description
    }

    TRAINING_RUN {
        int id PK
        int model_id FK
        string task
        string status
        string dataset_version
        datetime started_at
        datetime completed_at
        json metrics
        json parameters
        text logs
        string artifact_path
        int triggered_by_id FK
    }

    PREDICTION_LOG {
        int id PK
        int model_id FK
        string task
        int user_id FK
        json input_data
        json output_data
        float latency_ms
        bool success
        string error_message
    }

    CROP_RECOMMENDATION {
        int id PK
        int user_id FK
        int farm_id FK
        int model_id FK
        float nitrogen
        float phosphorus
        float potassium
        float temperature
        float humidity
        float soil_ph
        float rainfall
        string recommended_crop
        float confidence
        json top_predictions
        json input_factors
        text explanation
    }

    DISEASE_INFO {
        int id PK
        string label
        string crop_name
        string disease_name
        bool is_healthy
        text description
        text symptoms
        text prevention
        text treatment
        string severity
        string source_reference
    }

    DISEASE_DETECTION {
        int id PK
        int user_id FK
        int farm_id FK
        int crop_id FK
        int model_id FK
        string image
        string status
        string predicted_label
        string crop_name
        string disease_name
        float confidence
        bool is_healthy
        json top_predictions
        json recommendations
        string error_message
        datetime completed_at
    }

    YIELD_PREDICTION {
        int id PK
        int user_id FK
        int farm_id FK
        int crop_id FK
        int model_id FK
        string crop_name
        string season
        string state
        int year
        float area_hectares
        float rainfall
        float temperature
        float humidity
        float nitrogen
        float phosphorus
        float potassium
        float soil_ph
        float fertilizer
        float pesticide
        float historical_yield
        float predicted_yield
        string unit
        float confidence_low
        float confidence_high
        json features_used
        json model_metrics
    }

    ACTUAL_YIELD_RECORD {
        int id PK
        int user_id FK
        int farm_id FK
        int crop_id FK
        string crop_name
        string season
        int year
        float area_hectares
        float actual_yield
        string unit
        text notes
    }

    SOIL_TEST {
        int id PK
        int user_id FK
        int farm_id FK
        date sampled_on
        string source
        string lab_name
        string report_file
        float soil_ph
        float nitrogen
        float phosphorus
        float potassium
        float organic_carbon
        float moisture_percent
        float electrical_conductivity
        json assessment
        json fertilizer_support
        text notes
    }

    WEATHER_SNAPSHOT {
        int id PK
        int user_id FK
        int farm_id FK
        string source
        bool is_sample_data
        float temperature_c
        float humidity_percent
        float rainfall_mm
        float wind_speed_ms
        string condition
        json forecast
        json alerts
        json insights
        datetime fetched_at
    }

    IRRIGATION_RECOMMENDATION {
        int id PK
        int user_id FK
        int farm_id FK
        int crop_id FK
        string crop_stage
        float soil_moisture_percent
        float temperature_c
        float rainfall_mm
        float area_hectares
        float reference_et0_mm_day
        float crop_coefficient
        float net_water_requirement_mm
        float recommended_total_liters
        float recommended_liters_per_hectare
        int frequency_days
        json schedule
        float water_usage_liters
        text notes
    }

    WATER_USAGE {
        int id PK
        int farm_id FK
        int user_id FK
        date usage_date
        float liters
        string source
        text notes
    }

    FERTILIZER_RECOMMENDATION {
        int id PK
        int user_id FK
        int farm_id FK
        int crop_id FK
        int soil_test_id FK
        float nitrogen
        float phosphorus
        float potassium
        float soil_ph
        float area_hectares
        json deficiencies
        json recommendations
        json estimated_quantities
        text disclaimer
        bool is_lab_confirmed
    }

    FERTILIZER_APPLICATION {
        int id PK
        int user_id FK
        int farm_id FK
        int crop_id FK
        string product_name
        float quantity_kg
        date applied_on
        text notes
    }

    EXPENSE {
        int id PK
        int user_id FK
        int farm_id FK
        int crop_id FK
        string category
        string season
        date expense_date
        decimal amount
        string description
        float quantity
        string unit
        string vendor
        string receipt
    }

    REVENUE {
        int id PK
        int user_id FK
        int farm_id FK
        int crop_id FK
        string season
        date revenue_date
        float quantity
        string unit
        decimal unit_price
        decimal amount
        string buyer
        text notes
    }

    NOTIFICATION {
        int id PK
        int user_id FK
        string title
        text message
        string notification_type
        string action_url
        bool is_read
        datetime read_at
        json metadata
    }

    AUDIT_LOG {
        int id PK
        int user_id FK
        string action
        string entity_type
        string entity_id
        string description
        string ip_address
        string user_agent
        string method
        string path
        int status_code
        json metadata
    }

    USER ||--o| FARMER_PROFILE : "has"
    USER ||--o{ USER_ACTIVITY : "generates"
    USER ||--o{ NOTIFICATION : "receives"
    USER ||--o{ AUDIT_LOG : "performs"
    USER ||--o{ TRAINING_RUN : "triggered_by"
    USER ||--o{ PREDICTION_LOG : "requests"

    FARMER_PROFILE ||--o{ FARM : "owns"
    FARM ||--o{ CROP_HISTORY : "records"
    CROP ||--o{ CROP_HISTORY : "appears in"

    ML_MODEL ||--o{ TRAINING_RUN : "has"
    ML_MODEL ||--o{ PREDICTION_LOG : "logs"
    ML_MODEL ||--o{ CROP_RECOMMENDATION : "serves"
    ML_MODEL ||--o{ DISEASE_DETECTION : "serves"
    ML_MODEL ||--o{ YIELD_PREDICTION : "serves"

    USER ||--o{ CROP_RECOMMENDATION : "requests"
    FARM ||--o{ CROP_RECOMMENDATION : "scopes"
    USER ||--o{ DISEASE_DETECTION : "requests"
    FARM ||--o{ DISEASE_DETECTION : "scopes"
    CROP ||--o{ DISEASE_DETECTION : "optional crop"
    DISEASE_INFO ||..o{ DISEASE_DETECTION : "label reference (not FK)"
    USER ||--o{ YIELD_PREDICTION : "requests"
    FARM ||--o{ YIELD_PREDICTION : "scopes"
    CROP ||--o{ YIELD_PREDICTION : "optional crop"
    USER ||--o{ ACTUAL_YIELD_RECORD : "records"
    FARM ||--o{ ACTUAL_YIELD_RECORD : "scopes"
    CROP ||--o{ ACTUAL_YIELD_RECORD : "optional crop"

    USER ||--o{ SOIL_TEST : "submits"
    FARM ||--o{ SOIL_TEST : "has"
    SOIL_TEST ||--o{ FERTILIZER_RECOMMENDATION : "informs"
    USER ||--o{ FERTILIZER_RECOMMENDATION : "requests"
    FARM ||--o{ FERTILIZER_RECOMMENDATION : "scopes"
    CROP ||--o{ FERTILIZER_RECOMMENDATION : "optional crop"
    USER ||--o{ FERTILIZER_APPLICATION : "records"
    FARM ||--o{ FERTILIZER_APPLICATION : "has"
    CROP ||--o{ FERTILIZER_APPLICATION : "optional crop"

    USER ||--o{ WEATHER_SNAPSHOT : "requests"
    FARM ||--o{ WEATHER_SNAPSHOT : "has"
    USER ||--o{ IRRIGATION_RECOMMENDATION : "requests"
    FARM ||--o{ IRRIGATION_RECOMMENDATION : "has"
    CROP ||--o{ IRRIGATION_RECOMMENDATION : "optional crop"
    USER ||--o{ WATER_USAGE : "records"
    FARM ||--o{ WATER_USAGE : "has"

    USER ||--o{ EXPENSE : "records"
    FARM ||--o{ EXPENSE : "scopes"
    CROP ||--o{ EXPENSE : "optional crop"
    USER ||--o{ REVENUE : "records"
    FARM ||--o{ REVENUE : "scopes"
    CROP ||--o{ REVENUE : "optional crop"
```

## Relationship notes

- `USER → FARMER_PROFILE` is one-to-one; a user may have no farmer profile (for example an administrator), but a farm always belongs to exactly one farmer profile.
- `FARM → CROP_HISTORY` and `FARM → FARMER_PROFILE` are cascading ownership links. `CROP_HISTORY → CROP` uses `PROTECT`, so a crop cannot be deleted while history references it.
- Prediction rows use `SET_NULL` for optional `farm`, `crop`, and `model` links, preserving historical predictions if those records are removed. The `user` link cascades.
- `DISEASE_DETECTION.predicted_label` stores the classifier label and is **not** a foreign key to `DISEASE_INFO`; the relationship is a logical lookup by `label`. This is drawn as a non-identifying relationship.
- `FERTILIZER_RECOMMENDATION.soil_test` is optional but, when supplied, enforces farm ownership and derives `is_lab_confirmed` from the soil test source.
- `ACTUAL_YIELD_RECORD` is unique per `(user, crop_name, season, year, farm)`.
- Finance records keep optional `farm`/`crop` references and always belong to the recording user.
- `AUDIT_LOG`, `USER_ACTIVITY`, and `PREDICTION_LOG` are append-style operational tables used for governance and model monitoring.

## Ownership and visibility

- Farmers are scoped to rows whose `user` (or farm owner's user) matches them.
- Administrators and experts can see the wider platform set; researchers are intentionally read-oriented.
- List endpoints are paginated, and object-level permission classes enforce ownership on detail routes.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the request lifecycle and [DATASETS.md](DATASETS.md) for model provenance.
