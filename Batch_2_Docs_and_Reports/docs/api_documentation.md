# InfraScan — REST API Documentation

**Base API URL:** `http://localhost:8000/api` (or relative path in production)  
**Authentication Scheme:** HTTP Bearer Token (`Authorization: Bearer <jwt_token>`)  
**Data Exchange Format:** JSON (`application/json`) / Multipart Form (`multipart/form-data`)

---

## 1. Authentication Endpoints (`/api/auth`)

### 1.1 User Login
- **Method:** `POST`
- **Path:** `/api/auth/login`
- **Request Body:**
  ```json
  {
    "email": "marcus.vance@infrascan.gov",
    "password": "InfraScan2026!"
  }
  ```
- **Response (200 OK):**
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5...",
    "token_type": "bearer",
    "user": {
      "id": 1,
      "email": "marcus.vance@infrascan.gov",
      "full_name": "Dr. Marcus Vance, PE, SE",
      "role": "CIVIL_ENGINEER",
      "department": "Structural Engineering"
    }
  }
  ```

### 1.2 User Registration
- **Method:** `POST`
- **Path:** `/api/auth/register`
- **Request Body:**
  ```json
  {
    "email": "sarah.jenkins@infrascan.gov",
    "full_name": "Eng. Sarah Jenkins, PE",
    "password": "SecurePassword123!",
    "role": "CIVIL_ENGINEER",
    "department": "Infrastructure Integrity",
    "license_number": "PE-90214-CA"
  }
  ```
- **Response (201 Created):** User object.

### 1.3 Current User Profile
- **Method:** `GET`
- **Path:** `/api/auth/me`
- **Headers:** `Authorization: Bearer <token>`
- **Response (200 OK):** Current authenticated user profile.

---

## 2. Infrastructure Asset Endpoints (`/api/assets`)

### 2.1 List All Assets
- **Method:** `GET`
- **Path:** `/api/assets`
- **Query Parameters:** `type` (optional, e.g. `Bridges`), `condition` (optional)
- **Response (200 OK):** Array of asset objects.

### 2.2 Create Asset
- **Method:** `POST`
- **Path:** `/api/assets`
- **Required Roles:** `MANAGER`, `ADMIN`, `CIVIL_ENGINEER`
- **Request Body:**
  ```json
  {
    "code": "BRG-CA-402",
    "name": "Golden Gate Approach Viaduct Pier 4",
    "infrastructure_type": "Bridges",
    "location_name": "San Francisco, CA",
    "latitude": 37.8199,
    "longitude": -122.4783,
    "construction_year": 1937,
    "material_type": "Reinforced Concrete",
    "responsible_department": "Caltrans District 4",
    "inspection_frequency_months": 6,
    "current_condition": "Fair",
    "health_index": 74
  }
  ```

### 2.3 Update & Delete Asset
- **`PUT /api/assets/{asset_id}`:** Update asset fields.
- **`DELETE /api/assets/{asset_id}`:** Decommission asset (HTTP 204 No Content, restricted to `MANAGER` / `ADMIN`).

---

## 3. Image Upload & Quality Assessment (`/api/ai/quality` & `/api/inspections/upload`)

### 3.1 Direct Image Quality Assessment
- **Method:** `POST`
- **Path:** `/api/ai/quality`
- **Content-Type:** `multipart/form-data`
- **Form Data:** `file` (Binary image capture) or `image_url` (string)
- **Response (200 OK):**
  ```json
  {
    "is_valid": true,
    "quality_status": "EXCELLENT",
    "quality_score": 94.5,
    "width": 1200,
    "height": 896,
    "aspect_ratio": 1.34,
    "resolution": "1200x896 px",
    "channels": 3,
    "file_size_bytes": 195230,
    "blur_variance": 2271.75,
    "is_blurry": false,
    "average_luminance": 142.1,
    "is_low_light": false,
    "is_overexposed": false,
    "contrast_score": 52.3,
    "warnings": [],
    "rejection_reasons": [],
    "recommendation": "Ready for AI analysis"
  }
  ```

### 3.2 Inspection Image Upload
- **Method:** `POST`
- **Path:** `/api/inspections/upload`
- **Form Data:** `file` (Image file)
- **Response (201 Created):** Returns generated unique `url`, disk storage key, and OpenCV telemetry.

---

## 4. AI Multi-Model Inference (`/api/ai/infer`)

- **Method:** `POST`
- **Path:** `/api/ai/infer`
- **Content-Type:** `multipart/form-data`
- **Form Data:**
  - `file`: (Optional binary image file)
  - `image_url`: (Optional stored image URL)
  - `pixel_scale_mm`: (Optional optical calibration scale, e.g. `0.25`)
- **Response (200 OK):**
  ```json
  {
    "has_defect": true,
    "defect_type": "Concrete / Structural Crack",
    "crack_pattern": "Alligator (Map) Cracking",
    "confidence_score": 0.948,
    "severity": "Critical",
    "mask_url": "/uploads/masks/mask_3985320d348d4488.png",
    "mask_storage_key": "mask_3985320d348d4488.png",
    "measurements": {
      "is_calibrated": true,
      "unit": "mm",
      "length_px": 7772.0,
      "length_mm": 1943.0,
      "mean_width_px": 19.4,
      "mean_width_mm": 4.85,
      "max_width_px": 151.4,
      "max_width_mm": 37.86,
      "area_px": 237120,
      "area_mm2": 14820.0,
      "crack_density_pct": 8.42,
      "dominant_angle": 84.2,
      "branching_count": 12
    },
    "bounding_boxes": [
      { "x": 120, "y": 85, "width": 450, "height": 380, "confidence": 0.92, "source": "YOLOv8" },
      { "x": 140, "y": 100, "width": 410, "height": 340, "confidence": 0.95, "source": "U-Net Contour" }
    ],
    "yolo_detections": [
      { "x": 120, "y": 85, "width": 450, "height": 380, "bbox": [120, 85, 570, 465], "confidence": 0.92, "label": "crack", "source": "YOLOv8" }
    ],
    "quality_assessment": {
      "quality_status": "EXCELLENT",
      "quality_score": 94.5,
      "blur_variance": 2271.75,
      "resolution": "1200x896 px"
    },
    "preprocessing_info": {
      "processed_url": "/uploads/processed/proc_fdc78d301e1b.jpg",
      "operations_applied": ["Bilateral Denoising", "CLAHE Contrast Enhancement", "High-frequency Sharpening"]
    },
    "model_version": "InfraScan-MultiModel-v2.0 (U-Net + YOLOv8 + CNN)",
    "inference_time_ms": 3287.2
  }
  ```

---

## 5. Inspection Management (`/api/inspections`)

- **`GET /api/inspections`:** List inspection records.
- **`POST /api/inspections`:** Create new inspection record with findings and measurements.
- **`PUT /api/inspections/{id}/review`:** Professional Engineer sign-off and approval:
  ```json
  {
    "engineer_review_status": "Approved",
    "engineer_review_notes": "Structural shear crack verified by PE. Immediate pressure grouting required.",
    "overall_severity": "Critical",
    "maintenance_priority": "High Priority"
  }
  ```

---

## 6. Maintenance Work Orders (`/api/maintenance`)

- **`GET /api/maintenance`:** List active maintenance work orders.
- **`POST /api/maintenance`:** Create work order (Code, priority, deadline, estimated cost, assigned engineer).
- **`PUT /api/maintenance/{task_id}`:** Update work order progress (`Scheduled` -> `In Progress` -> `Completed`).
- **`DELETE /api/maintenance/{task_id}`:** Remove work order (Restricted to `MANAGER` / `ADMIN`).

---

## 7. Model Registry & Evaluation (`/api/ai/models`)

- **`GET /api/ai/models`:** List registered deep learning models.
- **`POST /api/ai/models/{id}/promote`:** Promote model checkpoint to Production (Admin only).
- **`POST /api/ai/models/{id}/rollback`:** Roll back model version (Admin only).
- **`GET /api/ai/evaluation-report`:** Returns comprehensive empirical evaluation metrics for all models.
