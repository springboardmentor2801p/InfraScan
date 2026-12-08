import os
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.auth import hash_password
from app.models import (
    User,
    InfrastructureAsset,
    Inspection,
    InspectionImage,
    DefectFinding,
    DefectMeasurement,
    MaintenanceTask,
    AuditLog,
    NotificationItem,
    AIModelRecord,
)

# Configurable local demo password (default for testing: InfraScan2026!)
DEMO_PASSWORD = os.getenv("DEFAULT_DEMO_PASSWORD", "InfraScan2026!")

DEMO_USERS = [
    {
        "full_name": "Dr. Marcus Vance, PE, SE",
        "email": "marcus.vance@infrascan.gov",
        "role": "CIVIL_ENGINEER",
        "department": "Structural Integrity & Forensic Engineering",
        "license_number": "PE-CA-89241",
        "avatar_url": "https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&q=80&w=256"
    },
    {
        "full_name": "Sarah Lin, CWI",
        "email": "sarah.lin@infrascan.gov",
        "role": "INSPECTOR",
        "department": "Field Operations & NDT Inspections",
        "license_number": "NDT-III-4421",
        "avatar_url": "https://images.unsplash.com/photo-1580489944761-15a19d654956?auto=format&fit=crop&q=80&w=256"
    },
    {
        "full_name": "Carlos Rodriguez",
        "email": "carlos.rodriguez@infrascan.gov",
        "role": "MAINTENANCE_ENGINEER",
        "department": "Civil Remediation & Asset Rehabilitation",
        "license_number": "CMRP-1092",
        "avatar_url": "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&q=80&w=256"
    },
    {
        "full_name": "Elena Rostova",
        "email": "elena.rostova@infrascan.gov",
        "role": "MANAGER",
        "department": "Capital Asset & Risk Management",
        "license_number": "PMP-88319",
        "avatar_url": "https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?auto=format&fit=crop&q=80&w=256"
    },
    {
        "full_name": "David Chen",
        "email": "david.chen@infrascan.gov",
        "role": "ADMIN",
        "department": "Infrastructure AI Systems & Security",
        "license_number": "CISSP-5501",
        "avatar_url": "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?auto=format&fit=crop&q=80&w=256"
    }
]

DEMO_ASSETS = [
    {
        "code": "BRG-CA-402",
        "name": "Golden Gate Approach Viaduct Pier 4",
        "infrastructure_type": "Bridges",
        "location_name": "San Francisco, CA (Presidio District)",
        "latitude": 37.8199,
        "longitude": -122.4783,
        "construction_year": 1984,
        "material_type": "Reinforced Concrete",
        "responsible_department": "State Dept of Transportation",
        "inspection_frequency_months": 6,
        "last_inspected_date": "2026-09-12",
        "next_inspection_due": "2027-03-12",
        "current_condition": "Critical",
        "health_index": 58,
        "image_url": "/assets/crack_bridge_pier_1792329008710.jpg",
        "description": "Bents 3-5 massive substructure reinforced concrete piers supporting highway elevation viaduct.",
        "criticality_tier": "Tier 1 - Critical"
    },
    {
        "code": "TUN-WA-819",
        "name": "Cascades Transit Bore #2 Arch Lining",
        "infrastructure_type": "Tunnels",
        "location_name": "King County, WA (East Portal)",
        "latitude": 47.4251,
        "longitude": -121.4132,
        "construction_year": 1996,
        "material_type": "Pre-stressed Concrete",
        "responsible_department": "Regional Transit Authority",
        "inspection_frequency_months": 3,
        "last_inspected_date": "2026-08-20",
        "next_inspection_due": "2026-11-20",
        "current_condition": "Poor",
        "health_index": 64,
        "image_url": "/assets/tunnel_lining_damage_1792329010120.jpg",
        "description": "Subterranean transit tunnel concrete arch crown experiencing water ingress and diagonal fractures.",
        "criticality_tier": "Tier 1 - Critical"
    },
    {
        "code": "BRG-NY-104",
        "name": "Hudson Interstate Overpass Beam Span 12",
        "infrastructure_type": "Bridges",
        "location_name": "Albany, NY (Mile Marker 23.4)",
        "latitude": 42.6526,
        "longitude": -73.7562,
        "construction_year": 1978,
        "material_type": "Reinforced Concrete",
        "responsible_department": "State Thruway Authority",
        "inspection_frequency_months": 6,
        "last_inspected_date": "2026-09-28",
        "next_inspection_due": "2027-03-28",
        "current_condition": "Critical",
        "health_index": 52,
        "image_url": "/assets/spalling_exposed_rebar_1792329009563.jpg",
        "description": "Corrosion-induced delamination spalling with exposed tension reinforcing rebar cage at pier cap.",
        "criticality_tier": "Tier 1 - Critical"
    },
    {
        "code": "ROD-TX-901",
        "name": "I-35 Expressway Corridor Pavement Mile 88",
        "infrastructure_type": "Roads",
        "location_name": "Austin, TX (South Corridor)",
        "latitude": 30.2672,
        "longitude": -97.7431,
        "construction_year": 2012,
        "material_type": "Asphalt Composite",
        "responsible_department": "Metropolitan Mobility Dept",
        "inspection_frequency_months": 12,
        "last_inspected_date": "2026-07-15",
        "next_inspection_due": "2027-07-15",
        "current_condition": "Fair",
        "health_index": 72,
        "image_url": "/assets/crack_asphalt_road_1792329010085.jpg",
        "description": "Heavy freight travel lane subject to reflective longitudinal cracking and thermal transverse fractures.",
        "criticality_tier": "Tier 2 - Major"
    },
    {
        "code": "RET-CO-338",
        "name": "Rocky Foothills Slope Retaining Wall Panel 7",
        "infrastructure_type": "Retaining walls",
        "location_name": "Boulder County, CO (Route 72)",
        "latitude": 39.9984,
        "longitude": -105.2913,
        "construction_year": 2005,
        "material_type": "Reinforced Concrete",
        "responsible_department": "County Public Works",
        "inspection_frequency_months": 12,
        "last_inspected_date": "2026-06-10",
        "next_inspection_due": "2027-06-10",
        "current_condition": "Poor",
        "health_index": 61,
        "image_url": "/assets/crack_concrete_wall_1792329009233.jpg",
        "description": "Cantilever gravity retaining wall showing progressive map/alligator pattern cracking and mineral efflorescence.",
        "criticality_tier": "Tier 2 - Major"
    },
    {
        "code": "DAM-AZ-771",
        "name": "Pine Valley Hydroelectric Spillway Monolith",
        "infrastructure_type": "Dams",
        "location_name": "Coconino County, AZ",
        "latitude": 34.8697,
        "longitude": -111.7609,
        "construction_year": 1968,
        "material_type": "Reinforced Concrete",
        "responsible_department": "Bureau of Water Reclamation",
        "inspection_frequency_months": 3,
        "last_inspected_date": "2026-09-05",
        "next_inspection_due": "2026-12-05",
        "current_condition": "Fair",
        "health_index": 78,
        "image_url": "/assets/crack_bridge_pier_1792329008710.jpg",
        "description": "Concrete gravity arch dam overflow spillway and discharge chute structural wall.",
        "criticality_tier": "Tier 1 - Critical"
    },
    {
        "code": "BLD-IL-552",
        "name": "Metro Civic Tower Subgrade Foundation B3",
        "infrastructure_type": "Buildings",
        "location_name": "Chicago, IL (Loop District)",
        "latitude": 41.8781,
        "longitude": -87.6298,
        "construction_year": 2001,
        "material_type": "Reinforced Concrete",
        "responsible_department": "Municipal Building Safety",
        "inspection_frequency_months": 12,
        "last_inspected_date": "2026-05-14",
        "next_inspection_due": "2027-05-14",
        "current_condition": "Good",
        "health_index": 89,
        "image_url": "/assets/crack_concrete_wall_1792329009233.jpg",
        "description": "Deep basement perimeter slurry diaphragm wall supporting 42-story commercial municipal tower.",
        "criticality_tier": "Tier 2 - Major"
    },
    {
        "code": "IND-TX-610",
        "name": "Gulf Petrochemical Port Marine Pier Berth 3",
        "infrastructure_type": "Industrial structures",
        "location_name": "Houston, TX (Ship Channel)",
        "latitude": 29.7604,
        "longitude": -95.3698,
        "construction_year": 1991,
        "material_type": "Steel-Concrete Composite",
        "responsible_department": "Port Authority Engineering",
        "inspection_frequency_months": 6,
        "last_inspected_date": "2026-08-30",
        "next_inspection_due": "2027-02-28",
        "current_condition": "Under Maintenance",
        "health_index": 68,
        "image_url": "/assets/spalling_exposed_rebar_1792329009563.jpg",
        "description": "Tidal zone heavy industrial loading wharf concrete pile cap subjected to marine chloride attack.",
        "criticality_tier": "Tier 1 - Critical"
    }
]

def seed_database(db: Session) -> None:
    """Populates the database with labeled demo records for local civil engineering workflow testing."""

    # 1. Seed Demo Personas
    hashed_pw = hash_password(DEMO_PASSWORD)
    user_map = {}
    for u in DEMO_USERS:
        existing = db.query(User).filter(User.email == u["email"]).first()
        if not existing:
            user = User(
                full_name=u["full_name"],
                email=u["email"],
                password_hash=hashed_pw,
                role=u["role"],
                department=u["department"],
                license_number=u["license_number"],
                avatar_url=u["avatar_url"]
            )
            db.add(user)
            db.flush()
            user_map[u["role"]] = user
        else:
            user_map[u["role"]] = existing

    # 2. Seed Infrastructure Assets
    asset_map = {}
    for a in DEMO_ASSETS:
        existing = db.query(InfrastructureAsset).filter(InfrastructureAsset.code == a["code"]).first()
        if not existing:
            asset = InfrastructureAsset(
                code=a["code"],
                name=a["name"],
                infrastructure_type=a["infrastructure_type"],
                location_name=a["location_name"],
                latitude=a["latitude"],
                longitude=a["longitude"],
                construction_year=a["construction_year"],
                material_type=a["material_type"],
                responsible_department=a["responsible_department"],
                inspection_frequency_months=a["inspection_frequency_months"],
                last_inspected_date=a["last_inspected_date"],
                next_inspection_due=a["next_inspection_due"],
                current_condition=a["current_condition"],
                health_index=a["health_index"],
                image_url=a["image_url"],
                description=a["description"],
                criticality_tier=a["criticality_tier"],
                created_by=user_map.get("INSPECTOR", list(user_map.values())[0]).id
            )
            db.add(asset)
            db.flush()
            asset_map[a["code"]] = asset
        else:
            asset_map[a["code"]] = existing

    # 3. Seed Representative Demo Inspections (Clearly labeled DEMO SEED RECORDS)
    if db.query(Inspection).count() == 0:
        pier4_asset = asset_map.get("BRG-CA-402")
        hudson_asset = asset_map.get("BRG-NY-104")
        inspector = user_map.get("INSPECTOR")
        ce = user_map.get("CIVIL_ENGINEER")

        if pier4_asset and inspector:
            demo_insp1 = Inspection(
                asset_id=pier4_asset.id,
                asset_name=pier4_asset.name,
                inspector_id=inspector.id,
                inspector_name=inspector.full_name,
                inspection_date="2026-09-12",
                status="Review-Required",
                notes="[DEMO RECORD] Severe longitudinal shear fracture observed along southwest quadrant of Pier 4. Crack width exceeds calibrated 4.2mm structural threshold with aggregate interlock loss.",
                weather_condition="Overcast, 15°C, 78% Relative Humidity",
                overall_severity="Critical / Requires Urgent Engineering Review",
                maintenance_priority="Urgent Engineering Review",
                engineer_review_status="Pending Review",
                engineer_review_notes="[DEMO NOTICE: PRESET CALIBRATION BENCHMARK] Preliminary screening indicates shear-dominant fracture propagating toward column base. Non-destructive ultrasound evaluation recommended.",
                is_demo_seed=True
            )
            db.add(demo_insp1)
            db.flush()

            demo_img1 = InspectionImage(
                inspection_id=demo_insp1.id,
                asset_id=pier4_asset.id,
                title="Pier 4 South Face Structural Fracture",
                structural_component="Substructure Pier Column Bent 4",
                original_name="crack_bridge_pier_demo.jpg",
                stored_name="crack_bridge_pier_1792329008710.jpg",
                image_url="/assets/crack_bridge_pier_1792329008710.jpg",
                width=1600,
                height=1200,
                blur_variance=245.0,
                is_blurry=False,
                average_luminance=122.0,
                is_low_light=False,
                quality_status="PASSED",
                quality_summary="[DEMO] Sharp edge fidelity and uniform ambient illumination.",
                uploaded_by=inspector.id
            )
            db.add(demo_img1)
            db.flush()

            # Seeded demo defect finding
            f1 = DefectFinding(
                image_id=demo_img1.id,
                label="Vertical Structural Crack",
                defect_type="Crack",
                crack_type="Vertical",
                confidence=0.96,
                bbox_x=0.52,
                bbox_y=0.04,
                bbox_width=0.22,
                bbox_height=0.92,
                is_demo_seed=True
            )
            db.add(f1)
            db.flush()

            # Seeded demo defect measurement
            m1 = DefectMeasurement(
                finding_id=f1.id,
                image_id=demo_img1.id,
                crack_length_px=840.0,
                crack_length_mm=722.4,
                average_width_px=8.6,
                average_width_mm=7.4,
                max_width_px=16.2,
                max_width_mm=13.9,
                crack_area_px=7224.0,
                crack_density_pct=0.376,
                orientation_deg=84.0,
                branching_count=3,
                is_calibrated=True,
                calibration_scale_mm_per_px=0.86,
                uncertainty_estimate_pct=4.2
            )
            db.add(m1)

        if hudson_asset and inspector and ce:
            demo_insp2 = Inspection(
                asset_id=hudson_asset.id,
                asset_name=hudson_asset.name,
                inspector_id=inspector.id,
                inspector_name=inspector.full_name,
                inspection_date="2026-09-28",
                status="Completed",
                notes="[DEMO RECORD] Extensive concrete spalling on bottom flange edge with heavily corroded tensile rebar. Cross-sectional steel loss estimated at 18-22%.",
                weather_condition="Clear, 19°C, 55% Relative Humidity",
                overall_severity="Critical / Requires Urgent Engineering Review",
                maintenance_priority="High Priority",
                engineer_review_status="Approved",
                engineer_review_notes="[DEMO NOTICE: PE SIGNED BENCHMARK] Confirmed severe spalling and active oxidation. Emergency work order issued for concrete breakout and cathodic protection.",
                reviewed_by=ce.full_name,
                reviewed_at="2026-09-29T09:15:00Z",
                is_demo_seed=True
            )
            db.add(demo_insp2)

    # 4. Seed Demo Maintenance Tasks
    if db.query(MaintenanceTask).count() == 0:
        hudson_asset = asset_map.get("BRG-NY-104")
        pier4_asset = asset_map.get("BRG-CA-402")
        tasks = [
            MaintenanceTask(
                code="WO-2026-4401",
                asset_id=hudson_asset.id if hudson_asset else 1,
                asset_name="Hudson Interstate Overpass Beam Span 12",
                title="Span 12 Flange Hydrodemolition & Cathodic Primer",
                description="[DEMO WORK ORDER] Mechanically breakout spalled concrete matrix to 25mm behind exposed rebar perimeter. Apply active zinc primer coating and micro-concrete patch.",
                priority="High Priority",
                status="In Progress",
                assigned_to_name="Carlos Rodriguez",
                assigned_to_role="Lead Maintenance Engineer",
                target_deadline="2026-10-25",
                recommended_action="Concrete Breakout & Cathodic Zinc Primer",
                estimated_cost_usd=28500.0,
                engineer_sign_off=True,
                created_date="2026-09-30"
            ),
            MaintenanceTask(
                code="WO-2026-4403",
                asset_id=pier4_asset.id if pier4_asset else 1,
                asset_name="Golden Gate Approach Viaduct Pier 4",
                title="Pier 4 Vertical Shear Fracture Epoxy Pressure Injection",
                description="[DEMO WORK ORDER] Core-drill 45-degree cross-fissure inspection ports every 200mm. Pressure-inject high-modulus, ultra-low viscosity structural epoxy (ASTM C881 Type I/IV).",
                priority="Urgent Engineering Review",
                status="Scheduled",
                assigned_to_name="Carlos Rodriguez",
                assigned_to_role="Lead Maintenance Engineer",
                target_deadline="2026-10-18",
                recommended_action="High-Modulus Structural Epoxy Pressure Injection",
                estimated_cost_usd=16800.0,
                engineer_sign_off=False,
                created_date="2026-09-15"
            )
        ]
        db.add_all(tasks)

    # 5. Seed Demo Audit Logs
    if db.query(AuditLog).count() == 0:
        logs = [
            AuditLog(
                timestamp="2026-09-29T09:15:22Z",
                user_id="usr-ce-01",
                user_name="Dr. Marcus Vance, PE, SE",
                user_role="CIVIL_ENGINEER",
                action="Approved Engineering Review",
                entity_type="Review",
                entity_id="INSP-2026-0928",
                details="[DEMO] Signed off preliminary AI severity Critical for Hudson Overpass Pier Cap with rebar loss recommendation."
            ),
            AuditLog(
                timestamp="2026-09-30T10:00:15Z",
                user_id="usr-maint-03",
                user_name="Carlos Rodriguez",
                user_role="MAINTENANCE_ENGINEER",
                action="Created Work Order",
                entity_type="WorkOrder",
                entity_id="WO-2026-4401",
                details="[DEMO] Issued remediation work order for concrete breakout & cathodic primer on Hudson Overpass Span 12."
            )
        ]
        db.add_all(logs)

    # 6. Seed Demo Notifications
    if db.query(NotificationItem).count() == 0:
        notifs = [
            NotificationItem(
                timestamp="10 minutes ago",
                title="Urgent Engineering Review Required",
                message="[DEMO NOTICE] Inspection on Golden Gate Approach Viaduct Pier 4 detected 13.9mm wide crack.",
                type="critical",
                read=False,
                link_tab="inspections"
            ),
            NotificationItem(
                timestamp="2 hours ago",
                title="Work Order Status Updated",
                message="[DEMO NOTICE] WO-2026-4401 concrete breakout on Hudson Overpass transitioned to In Progress.",
                type="info",
                read=False,
                link_tab="maintenance"
            )
        ]
        db.add_all(notifs)

    # 7. Seed AI Model Benchmark Registry (Reference Catalogue)
    if db.query(AIModelRecord).count() == 0:
        models = [
            AIModelRecord(
                model_key="mdl-yolo-v11",
                name="InfraScan-RDD2022-YOLOv8n-Damage",
                version="v2.1",
                architecture="YOLOv8n (3.15M params, CSPDarknet nano backbone)",
                task="Object Detection",
                training_dataset="RDD2022 Multi-Class Road Damage (38k images)",
                m_ap50=89.4,
                dice_score=0.0,
                f1_score=0.88,
                inference_time_ms=38,
                status="Active",
                description="[REFERENCE BENCHMARK] Multi-class defect bounding box detector trained for longitudinal cracks, transverse cracks, spalling, and potholes.",
                is_benchmark_reference=True
            ),
            AIModelRecord(
                model_key="mdl-unet-v20",
                name="InfraScan-UNet-CrackSeg",
                version="v2.0.1",
                architecture="U-Net++ with ResNet50 Encoder (35.6M params)",
                task="Semantic Segmentation",
                training_dataset="Crack500 + CrackForest CFD (1,600 high-res crops)",
                m_ap50=0.0,
                dice_score=86.8,
                f1_score=0.85,
                inference_time_ms=74,
                status="Active",
                description="[REFERENCE BENCHMARK] Pixel-level binary fissure segmentation providing continuous boundary extraction for millimeter width estimation.",
                is_benchmark_reference=True
            )
        ]
        db.add_all(models)

    db.commit()
    print("Database seeding completed successfully.")

if __name__ == "__main__":
    from app.database import engine, Base, SessionLocal
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        seed_database(session)
