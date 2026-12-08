# InfraScan — Relational Database Schema Documentation

**Database Engine:** SQLite (Production-ready for local embedded operation) / PostgreSQL + PostGIS Compatible  
**Database File:** `D:\InfraScan\backend\infra_scan.db`  
**ORM Framework:** SQLAlchemy 2.x with Declarative Base & Automatic Migrations

---

## 1. Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    USERS ||--o{ AUDIT_LOGS : generates
    USERS ||--o{ INSPECTIONS : performs
    INFRASTRUCTURE_ASSETS ||--o{ INSPECTIONS : contains
    INFRASTRUCTURE_ASSETS ||--o{ MAINTENANCE_TASKS : requires
    INSPECTIONS ||--o{ INSPECTION_IMAGES : includes
    INSPECTIONS ||--o{ MAINTENANCE_TASKS : triggers
    INSPECTION_IMAGES ||--o{ DEFECT_FINDINGS : detects
    DEFECT_FINDINGS ||--o{ DEFECT_MEASUREMENTS : quantifies
    USERS ||--o{ PASSWORD_RESET_TOKENS : receives
    AI_MODELS ||--o{ MODEL_TRAINING_LOGS : tracks

    USERS {
        int id PK
        string email UK
        string full_name
        string password_hash
        string role
        string department
        string license_number
        string avatar_url
        datetime created_at
    }

    INFRASTRUCTURE_ASSETS {
        int id PK
        string code UK
        string name
        string infrastructure_type
        string location_name
        float latitude
        float longitude
        int construction_year
        string material_type
        string responsible_department
        int inspection_frequency_months
        date last_inspected_date
        date next_inspection_due
        string current_condition
        int health_index
        string image_url
        string description
        string criticality_tier
        datetime created_at
    }

    INSPECTIONS {
        int id PK
        int asset_id FK
        string asset_name
        int inspector_id FK
        string inspector_name
        string inspection_date
        string status
        text notes
        string weather_condition
        string overall_severity
        string maintenance_priority
        string engineer_review_status
        text engineer_review_notes
        string reviewed_by
        datetime reviewed_at
        datetime created_at
    }

    INSPECTION_IMAGES {
        int id PK
        int inspection_id FK
        int asset_id FK
        string title
        string structural_component
        string original_name
        string stored_name
        string processed_name
        string image_url
        string processed_url
        int width
        int height
        float blur_variance
        boolean is_blurry
        float average_luminance
        boolean is_low_light
        string quality_status
        datetime uploaded_at
    }

    DEFECT_FINDINGS {
        int id PK
        int image_id FK
        string label
        string defect_type
        string crack_type
        string surface_damage_type
        float confidence
        int bbox_x
        int bbox_y
        int bbox_width
        int bbox_height
    }

    DEFECT_MEASUREMENTS {
        int id PK
        int finding_id FK
        int image_id FK
        float crack_length_px
        float crack_length_mm
        float average_width_px
        float average_width_mm
        float max_width_px
        float max_width_mm
        int crack_area_px
        float crack_density_pct
        float orientation_deg
        int branching_count
        boolean is_calibrated
        float calibration_scale_mm_per_px
    }

    MAINTENANCE_TASKS {
        int id PK
        string code UK
        int asset_id FK
        int inspection_id FK
        string asset_name
        string title
        text description
        string priority
        string status
        string assigned_to_name
        string assigned_to_role
        string target_deadline
        text recommended_action
        float estimated_cost_usd
        boolean engineer_sign_off
        datetime created_at
    }

    AUDIT_LOGS {
        int id PK
        datetime timestamp
        int user_id
        string user_name
        string user_role
        string action
        string entity_type
        string entity_id
        text details
    }

    AI_MODELS {
        int id PK
        string model_key UK
        string name
        string version
        string architecture
        string task
        string training_dataset
        float m_ap50
        float dice_score
        float f1_score
        float inference_time_ms
        string status
        text description
        boolean is_benchmark_reference
    }

    NOTIFICATIONS {
        int id PK
        datetime timestamp
        string title
        text message
        string type
        boolean read
        string link_tab
    }

    PASSWORD_RESET_TOKENS {
        int id PK
        int user_id FK
        string token UK
        datetime expires_at
        boolean used
        datetime created_at
    }

    MODEL_TRAINING_LOGS {
        int id PK
        string model_key
        int epoch
        float train_loss
        float val_loss
        float metric_score
        datetime created_at
    }
```

---

## 2. Table Specifications and Business Rules

1. **`users` Table:**
   - Stores user credentials and engineering profiles.
   - Password hashes are computed using `bcrypt` (work factor = 12). Plaintext passwords are never persisted.
   - Enforces unique email constraint. Role field determines API authorization level.

2. **`infrastructure_assets` Table:**
   - Maintains physical infrastructure inventory.
   - Includes geographic coordinates (`latitude`, `longitude`) for interactive GIS mapping.
   - Tracks `health_index` (0–100%) and condition tiers (`Good`, `Fair`, `Poor`, `Critical`).

3. **`inspections` Table:**
   - Formal inspection records tied to an asset and inspector.
   - Two-phase sign-off: initially created as `Review-Required` or `Pending Review`, and only marked `Approved` / `Completed` when signed off by a Professional Engineer (`engineer_review_status`).

4. **`inspection_images` Table:**
   - Captures metadata for structural surface photos.
   - Stores OpenCV quality metrics: `blur_variance`, `is_blurry`, `average_luminance`, `is_low_light`, and `quality_status`.

5. **`defect_findings` Table:**
   - Discrete defects identified in an image.
   - Stores bounding-box coordinates `[bbox_x, bbox_y, bbox_width, bbox_height]`, confidence score, defect classification, and crack morphology.

6. **`defect_measurements` Table:**
   - Quantified physical dimensions from mask skeletonization.
   - Strictly enforces calibration awareness: `crack_length_mm` and `max_width_mm` are populated only if `is_calibrated = True`.

7. **`maintenance_tasks` Table:**
   - Remediation work orders generated based on inspection findings.
   - Enforces unique work order code (`WO-YYYY-XXXX`). Requires `engineer_sign_off` before execution.

8. **`audit_logs` Table:**
   - Immutable regulatory audit trail.
   - Every security event, asset alteration, inspection approval, and work order creation automatically inserts an audit record with timestamp and acting user identity.
