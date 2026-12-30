# FactoryVision AI 360 — Database ER Diagram (Phase 5)

Compatible with **PostgreSQL 16** (Docker/production) and **SQLite** (zero-Docker local dev & tests).
Large image files are **never** stored as BLOBs; tables store relative file-path references only.

```mermaid
erDiagram
    USERS {
        int id PK
        string email UK
        string full_name
        string hashed_password
        string role
        bool is_active
        datetime created_at
    }

    MACHINES {
        int id PK
        string machine_code UK
        string name
        string machine_type
        string line_name
        string status
        bool is_simulated
        float operating_hours
    }

    AUTOMOTIVE_COMPONENTS {
        int id PK
        string code UK
        string name
        string category
        text description
    }

    PRODUCTION_BATCHES {
        int id PK
        string batch_code UK
        string product_name
        int target_quantity
        int completed_quantity
        int defect_quantity
        string status
        bool is_simulated
    }

    PRODUCTS {
        int id PK
        string product_identifier UK
        int batch_id FK
        string model_name
        string overall_status
    }

    ASSEMBLY_CONFIGS {
        int id PK
        string config_id UK
        string name
        json expected_components
        bool allow_unexpected
        bool is_default
    }

    COMPONENT_DETECTIONS {
        int id PK
        string detection_id UK
        int product_id FK
        string source
        string model_name
        int total_detected
        json counts_json
        string annotated_image_path
    }

    ASSEMBLY_INSPECTIONS {
        int id PK
        string inspection_id UK
        int product_id FK
        string config_name
        string status
        float compliance_score_percent
        json missing_json
    }

    DEFECT_INSPECTIONS {
        int id PK
        string inspection_id UK
        int product_id FK
        string model_mode
        string classification
        string severity
        float anomaly_score
        string overlay_image_path
    }

    QUALITY_PREDICTIONS {
        int id PK
        string prediction_id UK
        int product_id FK
        float quality_fail_probability
        string risk_category
        string model_used
    }

    SENSOR_READINGS {
        int id PK
        int machine_id FK
        string machine_code
        float air_temperature_k
        float process_temperature_k
        int rotational_speed_rpm
        float torque_nm
        int tool_wear_min
        float vibration_mm_s
        bool is_simulated
        datetime timestamp
    }

    MAINTENANCE_ALERTS {
        int id PK
        string alert_id UK
        int machine_id FK
        string machine_code
        string severity
        float failure_risk_percent
        bool is_simulated
        bool resolved
    }

    PRODUCTION_RECORDS {
        int id PK
        int batch_id FK
        int machine_id FK
        date record_date
        int units_produced
        int units_inspected
        int units_defective
        float downtime_minutes
        bool is_simulated
    }

    INSPECTION_REPORTS {
        int id PK
        string report_code UK
        int product_id FK
        int component_detection_id FK
        int assembly_inspection_id FK
        int defect_inspection_id FK
        string final_status
    }

    PRODUCTION_BATCHES ||--o{ PRODUCTS : contains
    PRODUCTION_BATCHES ||--o{ PRODUCTION_RECORDS : tracks
    MACHINES ||--o{ SENSOR_READINGS : emits
    MACHINES ||--o{ MAINTENANCE_ALERTS : triggers
    MACHINES ||--o{ PRODUCTION_RECORDS : logs
    PRODUCTS ||--o{ COMPONENT_DETECTIONS : scanned_in
    PRODUCTS ||--o{ ASSEMBLY_INSPECTIONS : verified_in
    PRODUCTS ||--o{ DEFECT_INSPECTIONS : inspected_in
    PRODUCTS ||--o{ QUALITY_PREDICTIONS : scored_in
    PRODUCTS ||--o{ INSPECTION_REPORTS : summarizes
    COMPONENT_DETECTIONS ||--o{ INSPECTION_REPORTS : linked
    ASSEMBLY_INSPECTIONS ||--o{ INSPECTION_REPORTS : linked
    DEFECT_INSPECTIONS ||--o{ INSPECTION_REPORTS : linked
```
