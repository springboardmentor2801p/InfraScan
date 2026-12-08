import os
import cv2
import numpy as np
from datetime import datetime, timedelta
import bcrypt
from shared.database.db import SessionLocal, init_db
from shared.database.models import (
    User, InfrastructureAsset, Inspection, InspectionImage,
    AnalysisResult, DetectedCrack, SurfaceDamageDefect,
    DamageSeverityAssessment, MaintenanceTask, Notification, ModelVersion, AuditLog
)
from shared.config.settings import settings

def hash_password(password: str) -> str:
    pwd_bytes = password.encode("utf-8")[:72]
    return bcrypt.hashpw(pwd_bytes, bcrypt.gensalt()).decode("utf-8")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    pwd_bytes = plain_password.encode("utf-8")[:72]
    return bcrypt.checkpw(pwd_bytes, hashed_password.encode("utf-8"))

def generate_synthetic_concrete_image(
    filename: str,
    defect_type: str = "crack",
    output_dir: str = str(settings.UPLOAD_DIR)
) -> str:
    """
    Generates realistic concrete texture with synthesized cracks or defects,
    saving to disk for immediate testing.
    """
    os.makedirs(output_dir, exist_ok=True)
    filepath = os.path.join(output_dir, filename)

    # Base concrete texture: mid-gray with gaussian noise
    width, height = 640, 640
    base_gray = np.random.normal(160, 20, (height, width)).clip(100, 220).astype(np.uint8)
    # Add subtle low-frequency aggregate texture
    low_freq = cv2.GaussianBlur(np.random.normal(0, 15, (height, width)), (45, 45), 0)
    concrete = (base_gray.astype(np.float32) + low_freq).clip(80, 225).astype(np.uint8)
    img_bgr = cv2.cvtColor(concrete, cv2.COLOR_GRAY2BGR)

    if defect_type == "crack":
        # Draw realistic jagged branching crack
        pts = [(80, 320)]
        curr_x, curr_y = 80, 320
        for _ in range(35):
            curr_x += np.random.randint(12, 18)
            curr_y += np.random.randint(-7, 9)
            curr_y = np.clip(curr_y, 100, 540)
            pts.append((curr_x, curr_y))

        # Main dark fissure
        for i in range(len(pts) - 1):
            thickness = np.random.randint(2, 5)
            cv2.line(img_bgr, pts[i], pts[i+1], (35, 30, 28), thickness, cv2.LINE_AA)

        # Branch
        branch_start = pts[len(pts) // 2]
        bx, by = branch_start
        for _ in range(12):
            bx += np.random.randint(8, 14)
            by += np.random.randint(6, 14)
            cv2.line(img_bgr, branch_start, (bx, by), (40, 35, 30), 2, cv2.LINE_AA)
            branch_start = (bx, by)

    elif defect_type == "spalling":
        # Concrete spalling: chipped surface with exposed darker rough aggregate
        center = (320, 320)
        axes = (140, 90)
        cv2.ellipse(img_bgr, center, axes, 25, 0, 360, (70, 65, 60), -1)
        # Add exposed rebar lines
        cv2.line(img_bgr, (220, 300), (420, 310), (30, 50, 120), 8, cv2.LINE_AA)  # Rust brown/red
        cv2.line(img_bgr, (230, 340), (410, 350), (25, 45, 110), 8, cv2.LINE_AA)

    elif defect_type == "pothole":
        # Pothole in asphalt
        img_bgr = (img_bgr * 0.5).astype(np.uint8)  # darker asphalt
        cv2.circle(img_bgr, (320, 320), 120, (20, 20, 20), -1)
        cv2.circle(img_bgr, (320, 320), 130, (50, 50, 50), 3)

    cv2.imwrite(filepath, img_bgr)
    return filepath

def seed_database():
    """Seeds the database with essential roles, assets, model versions, and inspections."""
    init_db()
    db = SessionLocal()

    try:
        # 1. Seed Users (All 5 roles)
        if db.query(User).count() == 0:
            print("Seeding initial users for all 5 roles...")
            users = [
                User(
                    username="admin",
                    email="admin@infrascan.civil.org",
                    hashed_password=hash_password("admin123"),
                    full_name="Dr. Elena Vance (System Administrator)",
                    role="Administrator",
                    department="IT & System Architecture"
                ),
                User(
                    username="civil_eng",
                    email="engineer@infrascan.civil.org",
                    hashed_password=hash_password("engineer123"),
                    full_name="Marcus Brody, PE (Senior Structural Engineer)",
                    role="Civil Engineer",
                    department="Structural Integrity & Forensics"
                ),
                User(
                    username="inspector",
                    email="inspector@infrascan.civil.org",
                    hashed_password=hash_password("inspector123"),
                    full_name="Sarah Jenkins (Senior Field Inspector)",
                    role="Infrastructure Inspector",
                    department="Field Operations"
                ),
                User(
                    username="maint_eng",
                    email="maintenance@infrascan.civil.org",
                    hashed_password=hash_password("maint123"),
                    full_name="David Rodriguez (Maintenance Lead)",
                    role="Maintenance Engineer",
                    department="Public Works Maintenance"
                ),
                User(
                    username="manager",
                    email="manager@infrascan.civil.org",
                    hashed_password=hash_password("manager123"),
                    full_name="Claire Henderson (Director of Infrastructure)",
                    role="Infrastructure Manager",
                    department="Municipal Asset Management"
                ),
            ]
            db.add_all(users)
            db.commit()

        # 2. Seed Infrastructure Assets (All 8 types)
        if db.query(InfrastructureAsset).count() == 0:
            print("Seeding target infrastructure assets (8 infrastructure types)...")
            assets = [
                InfrastructureAsset(
                    asset_uid="BLD-2026-001",
                    name="Metropolitan Civic Center Tower",
                    asset_type="Buildings",
                    location_name="450 Government Way, Central District",
                    latitude=37.7749,
                    longitude=-122.4194,
                    construction_year=1988,
                    material_type="Reinforced Concrete",
                    responsible_department="Municipal Facilities",
                    inspection_frequency_months=6,
                    maintenance_history="2022: Seismic retrofit column reinforcement.",
                    condition_score=82.5
                ),
                InfrastructureAsset(
                    asset_uid="BRG-2026-002",
                    name="Golden Valley Suspension Bridge Pier 4",
                    asset_type="Bridges",
                    location_name="Highway 101 Crossing, River Mile 14",
                    latitude=37.8199,
                    longitude=-122.4783,
                    construction_year=1974,
                    material_type="Prestressed Concrete",
                    responsible_department="State Department of Transportation",
                    inspection_frequency_months=3,
                    maintenance_history="2020: Pier cap deck sealing and joint rehabilitation.",
                    condition_score=68.0
                ),
                InfrastructureAsset(
                    asset_uid="ROA-2026-003",
                    name="North Arterial Expressway - Section 4",
                    asset_type="Roads",
                    location_name="Interstate Milepost 42 to 48",
                    latitude=37.8715,
                    longitude=-122.2730,
                    construction_year=2005,
                    material_type="Asphalt & Concrete Base",
                    responsible_department="Highways Maintenance Division",
                    inspection_frequency_months=4,
                    maintenance_history="2023: Surface milling and asphalt overlay.",
                    condition_score=74.0
                ),
                InfrastructureAsset(
                    asset_uid="TUN-2026-004",
                    name="Cascade Mountain Transit Tunnel Lining",
                    asset_type="Tunnels",
                    location_name="Cascade Pass Underground Portal",
                    latitude=37.7500,
                    longitude=-122.4400,
                    construction_year=1995,
                    material_type="Shotcrete & Precast Segmental Concrete",
                    responsible_department="Regional Transit Authority",
                    inspection_frequency_months=3,
                    maintenance_history="2021: Drainage grouting and water leakage remediation.",
                    condition_score=71.5
                ),
                InfrastructureAsset(
                    asset_uid="DAM-2026-005",
                    name="Pine Creek Hydroelectric Dam Spillway",
                    asset_type="Dams",
                    location_name="Pine Creek Reservoir, Upper Basin",
                    latitude=37.9100,
                    longitude=-122.3500,
                    construction_year=1968,
                    material_type="Mass Concrete",
                    responsible_department="Water Resources & Hydro Power",
                    inspection_frequency_months=3,
                    maintenance_history="2019: Stilling basin concrete erosion repair.",
                    condition_score=79.0
                ),
                InfrastructureAsset(
                    asset_uid="STR-2026-006",
                    name="Harbor Deepwater Wharf Retaining Pier",
                    asset_type="Concrete structures",
                    location_name="Port Terminal Berth 9",
                    latitude=37.7955,
                    longitude=-122.3937,
                    construction_year=1982,
                    material_type="Marine Reinforced Concrete",
                    responsible_department="Port Authority Engineering",
                    inspection_frequency_months=6,
                    maintenance_history="2023: Cathodic protection anode replacement.",
                    condition_score=64.0
                ),
                InfrastructureAsset(
                    asset_uid="WAL-2026-007",
                    name="West Slope Highway Retaining Wall",
                    asset_type="Retaining walls",
                    location_name="Mountain View Canyon Road Km 12",
                    latitude=37.7600,
                    longitude=-122.5000,
                    construction_year=2012,
                    material_type="Reinforced Concrete Cantilever",
                    responsible_department="County Public Works",
                    inspection_frequency_months=6,
                    maintenance_history="Routine drainage weep hole clearing.",
                    condition_score=91.0
                ),
                InfrastructureAsset(
                    asset_uid="IND-2026-008",
                    name="Coastal Power Plant Cooling Tower Shell",
                    asset_type="Industrial structures",
                    location_name="Industrial Energy Park Sector B",
                    latitude=37.7200,
                    longitude=-122.3800,
                    construction_year=1991,
                    material_type="Thin-Shell Reinforced Concrete",
                    responsible_department="Plant Infrastructure Operations",
                    inspection_frequency_months=6,
                    maintenance_history="2021: Exterior hyperbola surface inspection.",
                    condition_score=76.0
                ),
            ]
            db.add_all(assets)
            db.commit()

        # 3. Seed Model Versions
        if db.query(ModelVersion).count() == 0:
            print("Seeding baseline & advanced AI model versions...")
            models = [
                ModelVersion(
                    model_name="InfraScan-YOLOv8-CrackDetect",
                    model_task="Detection",
                    version_string="v1.2.0",
                    framework="PyTorch / ONNX",
                    architecture="YOLOv8n-CrackLocalizer",
                    weights_path="models/yolov8_crack.pt",
                    mAP_50=0.884,
                    iou=0.762,
                    accuracy=0.912,
                    f1_score=0.895,
                    is_active=True
                ),
                ModelVersion(
                    model_name="InfraScan-AttentionUNet-Segmentor",
                    model_task="Segmentation",
                    version_string="v2.0.1",
                    framework="PyTorch",
                    architecture="Attention U-Net with ResNet34 Backbone",
                    weights_path="models/attention_unet.pt",
                    mAP_50=0.891,
                    dice_coeff=0.873,
                    iou=0.781,
                    accuracy=0.948,
                    f1_score=0.879,
                    is_active=True
                ),
                ModelVersion(
                    model_name="InfraScan-ResNet50-CrackClassifier",
                    model_task="Classification",
                    version_string="v1.0.0",
                    framework="PyTorch",
                    architecture="ResNet-50 Concrete Crack Multi-Type Classifier",
                    weights_path="models/resnet50_classifier.pt",
                    accuracy=0.925,
                    f1_score=0.918,
                    is_active=True
                ),
                ModelVersion(
                    model_name="InfraScan-SegFormer-MultiDefect",
                    model_task="Multi-Class Defect",
                    version_string="v3.0.0",
                    framework="PyTorch / Transformer",
                    architecture="SegFormer-B2 Civil Surface Damage Engine",
                    weights_path="models/segformer_b2.pt",
                    mAP_50=0.865,
                    dice_coeff=0.842,
                    iou=0.755,
                    accuracy=0.931,
                    f1_score=0.870,
                    is_active=True
                ),
            ]
            db.add_all(models)
            db.commit()

        # 4. Generate Sample Test Images and Inspection
        sample_img_crack = generate_synthetic_concrete_image("sample_bridge_pier_crack.jpg", "crack")
        sample_img_spall = generate_synthetic_concrete_image("sample_dam_spalling.jpg", "spalling")
        sample_img_pothole = generate_synthetic_concrete_image("sample_road_pothole.jpg", "pothole")

        print("Database seeding completed successfully.")

    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
