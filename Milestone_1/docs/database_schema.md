# InfraScan – Database Schema Specification (Milestone 1)

## Relational Entity-Relationship (ER) Overview

### 1. Table `users`
* `id`: INTEGER, Primary Key
* `username`: VARCHAR(50), Unique, Indexed
* `email`: VARCHAR(100), Unique, Indexed
* `hashed_password`: VARCHAR(255)
* `full_name`: VARCHAR(100)
* `role`: ENUM ('Civil Engineer', 'Infrastructure Inspector', 'Maintenance Engineer', 'Infrastructure Manager', 'Administrator')
* `department`: VARCHAR(100)
* `is_active`: BOOLEAN (default TRUE)
* `created_at`: TIMESTAMP

### 2. Table `infrastructure_assets`
* `id`: INTEGER, Primary Key
* `asset_uid`: VARCHAR(50), Unique, Indexed
* `name`: VARCHAR(150)
* `asset_type`: ENUM ('Buildings', 'Bridges', 'Roads', 'Tunnels', 'Dams', 'Concrete structures', 'Retaining walls', 'Industrial structures')
* `location_name`: VARCHAR(200)
* `latitude`: FLOAT
* `longitude`: FLOAT
* `construction_year`: INTEGER
* `material_type`: VARCHAR(100)
* `responsible_department`: VARCHAR(100)
* `inspection_frequency_months`: INTEGER (default 6)
* `maintenance_history`: TEXT
* `condition_score`: FLOAT (0.0 - 100.0)
* `created_at`: TIMESTAMP

### 3. Table `inspections`
* `id`: INTEGER, Primary Key
* `inspection_uid`: VARCHAR(50), Unique, Indexed
* `asset_id`: INTEGER, FK -> `infrastructure_assets.id`
* `inspector_id`: INTEGER, FK -> `users.id`
* `inspection_date`: TIMESTAMP
* `status`: ENUM ('Scheduled', 'In Progress', 'Completed', 'Under Review')
* `notes`: TEXT
* `weather_conditions`: VARCHAR(100)
* `review_status`: ENUM ('Pending', 'Approved', 'Needs Engineering Review')
* `reviewed_by_id`: INTEGER, FK -> `users.id`, Nullable
* `reviewed_at`: TIMESTAMP, Nullable
* `created_at`: TIMESTAMP

### 4. Table `inspection_images`
* `id`: INTEGER, Primary Key
* `inspection_id`: INTEGER, FK -> `inspections.id`
* `file_path`: VARCHAR(255)
* `original_filename`: VARCHAR(255)
* `image_source`: ENUM ('Mobile Camera', 'Digital Camera', 'Drone Imagery', 'Gallery Selection', 'Public Dataset')
* `file_size_kb`: FLOAT
* `width`: INTEGER
* `height`: INTEGER
* `blur_score`: FLOAT (Laplacian variance)
* `is_blurry`: BOOLEAN
* `brightness_score`: FLOAT (Mean luminance)
* `is_low_light`: BOOLEAN
* `quality_assessment_passed`: BOOLEAN
* `validation_errors`: TEXT
* `captured_at`: TIMESTAMP
* `uploaded_at`: TIMESTAMP

### 5. Table `analysis_results`
* `id`: INTEGER, Primary Key
* `image_id`: INTEGER, FK -> `inspection_images.id`, Unique
* `crack_detected`: BOOLEAN
* `confidence_score`: FLOAT
* `normal_vs_damaged`: VARCHAR(50)
* `preprocessed_image_path`: VARCHAR(255)
* `mask_image_path`: VARCHAR(255)
* `overlay_image_path`: VARCHAR(255)
* `gradcam_image_path`: VARCHAR(255)
* `model_version_id`: INTEGER, FK -> `model_versions.id`, Nullable
* `execution_time_ms`: FLOAT
* `created_at`: TIMESTAMP

### 6. Table `detected_cracks`
* `id`: INTEGER, Primary Key
* `analysis_id`: INTEGER, FK -> `analysis_results.id`
* `bbox_x`: INTEGER, `bbox_y`: INTEGER, `bbox_w`: INTEGER, `bbox_h`: INTEGER
* `crack_type`: VARCHAR(50)
* `confidence`: FLOAT
* `length_px`: FLOAT, `max_width_px`: FLOAT, `avg_width_px`: FLOAT
* `length_mm`: FLOAT, `max_width_mm`: FLOAT, `avg_width_mm`: FLOAT
* `orientation_deg`: FLOAT, `orientation_class`: VARCHAR(50)
* `branching_points_count`: INTEGER

### 7. Table `surface_damage_defects`
* `id`: INTEGER, Primary Key
* `analysis_id`: INTEGER, FK -> `analysis_results.id`
* `defect_category`: VARCHAR(100)
* `bbox_x`: INTEGER, `bbox_y`: INTEGER, `bbox_w`: INTEGER, `bbox_h`: INTEGER
* `confidence`: FLOAT, `severity_level`: VARCHAR(50), `area_px`: FLOAT, `area_cm2`: FLOAT

### 8. Table `damage_severity_assessments`
* `id`: INTEGER, Primary Key
* `analysis_id`: INTEGER, FK -> `analysis_results.id`, Unique
* `overall_severity`: ENUM ('No Visible Damage', 'Minor', 'Moderate', 'Severe', 'Critical')
* `crack_density_percent`: FLOAT
* `total_crack_area_px`: FLOAT, `inspected_surface_area_px`: FLOAT, `damage_score`: FLOAT
* `priority_category`: ENUM ('Routine Monitoring', 'Low Priority', 'Medium Priority', 'High Priority', 'Urgent Engineering Review')
* `engineering_recommendation`: TEXT, `rationale`: TEXT, `assessed_at`: TIMESTAMP

### 9. Table `maintenance_tasks`
* `id`: INTEGER, Primary Key
* `asset_id`: INTEGER, FK -> `infrastructure_assets.id`
* `inspection_id`: INTEGER, FK -> `inspections.id`
* `task_title`: VARCHAR(150), `description`: TEXT
* `priority`: ENUM ('Routine Monitoring', 'Low', 'Medium', 'High', 'Urgent Engineering Review')
* `status`: ENUM ('Pending', 'Assigned', 'In Progress', 'Completed', 'Cancelled')
* `assigned_to_id`: INTEGER, FK -> `users.id`, `created_by_id`: INTEGER, FK -> `users.id`
* `deadline`: TIMESTAMP, `resolution_notes`: TEXT, `resolved_at`: TIMESTAMP, `created_at`: TIMESTAMP

### 10. Table `notifications`
* `id`: INTEGER, Primary Key
* `user_id`: INTEGER, FK -> `users.id`
* `title`: VARCHAR(150), `message`: TEXT
* `alert_level`: ENUM ('Informational', 'Low', 'Medium', 'High', 'Critical')
* `event_type`: VARCHAR(100), `is_read`: BOOLEAN, `related_entity_type`: VARCHAR(50), `related_entity_id`: INTEGER, `created_at`: TIMESTAMP

### 11. Table `audit_logs`
* `id`: INTEGER, Primary Key
* `user_id`: INTEGER, FK -> `users.id`, `username`: VARCHAR(50), `action`: VARCHAR(100)
* `entity_type`: VARCHAR(50), `entity_id`: INTEGER, `details_json`: TEXT, `ip_address`: VARCHAR(50), `timestamp`: TIMESTAMP

### 12. Table `model_versions`
* `id`: INTEGER, Primary Key
* `model_name`: VARCHAR(100), `model_task`: VARCHAR(50), `version_string`: VARCHAR(20)
* `framework`: VARCHAR(50), `architecture`: VARCHAR(100), `weights_path`: VARCHAR(255)
* `mAP_50`: FLOAT, `dice_coeff`: FLOAT, `iou`: FLOAT, `accuracy`: FLOAT, `f1_score`: FLOAT, `is_active`: BOOLEAN, `registered_at`: TIMESTAMP
