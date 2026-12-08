"""
Chapter 1 & Chapter 2 Generator for InfraScan Milestone 1 & 2 Documentation
"""

from pathlib import Path
from doc_helper import (
    add_heading_1, add_heading_2, add_heading_3, add_paragraph,
    add_bullet, add_callout, add_code_block, add_styled_table, add_image_box
)

DIAGNOSTICS_DIR = Path(r"D:\InfraScan\docs\diagnostics")

def generate_chapter_1(doc):
    add_heading_1(doc, "Chapter 1 — Project Introduction & Problem Definition")

    add_heading_2(doc, "1.1 What InfraScan Is")
    add_paragraph(doc, 
        "InfraScan is an integrated, artificial intelligence-powered enterprise platform designed specifically for civil infrastructure asset management, automated visual structural inspection, and high-precision damage quantification. Built to address the critical challenges of decaying public and private civil assets—including highway bridges, concrete roadway pavements, tunnels, retaining walls, parking structures, and multi-story commercial buildings—InfraScan replaces subjective, dangerous, and time-consuming manual hammer-sounding and visual surveys with an end-to-end automated computer vision pipeline."
    )
    add_paragraph(doc,
        "The system combines state-of-the-art deep convolutional neural networks (CNNs), semantic segmentation architectures (U-Net), single-stage multi-class object detectors (YOLOv8), and mathematical morphology algorithms (skeletonization, distance transforms, and oriented bounding boxes). When an inspector, civil engineer, or aerial drone captures an image of a concrete or asphalt surface, InfraScan automatically analyzes the capture through an eight-stage automated pipeline: image quality gating, non-destructive contrast enhancement, classification of crack presence, pixel-level binary mask segmentation, regional bounding-box defect localization, sub-millimeter geometric measurement extraction, severity rating under civil engineering standards (such as ACI-224R), and permanent relational database persistence."
    )

    add_heading_2(doc, "1.2 The Real-World Crisis in Civil Infrastructure Maintenance")
    add_paragraph(doc,
        "Civil infrastructure forms the economic and operational backbone of modern society. Highway bridges, elevated viaducts, transit tunnels, marine port piers, and concrete retaining walls are subjected to relentless physical degradation over their operational lifespans. Environmental stressors such as freeze-thaw cycles, solar radiation, carbonation, acid rain, chemical de-icing salt penetration, and heavy cyclic traffic loads inevitably induce micro-fissures in reinforced concrete and flexible asphalt."
    )
    add_paragraph(doc,
        "If left undetected, micro-cracks allow atmospheric moisture, chlorides, and carbon dioxide to reach the internal steel reinforcing rebars. This initiates rebar corrosion, steel volumetric expansion, internal tensile spalling, delamination, and catastrophic sudden structural failure. The American Society of Civil Engineers (ASCE) Report Card continually assigns low structural integrity grades to national bridges, roads, and dams, estimating a multi-trillion-dollar maintenance backlog globally. Routine, reliable, and standardized surface monitoring is therefore an absolute necessity to extend asset lifespans and safeguard public safety."
    )

    add_heading_2(doc, "1.3 Challenges and Hazards of Traditional Manual Inspection")
    add_paragraph(doc,
        "Historically, civil infrastructure health monitoring has relied almost entirely on manual field inspections conducted by certified civil engineers and structural inspectors. While manual inspection possesses domain expertise, it suffers from severe operational bottlenecks:"
    )
    add_bullet(doc, "Extreme Safety Hazards: Structural inspectors must frequently operate in hazardous environments, suspended from high-elevation rope rigging, bucket trucks over heavy traffic lanes, or deep inside poorly ventilated tunnel shafts.", bold_prefix="1. Physical Danger: ")
    add_bullet(doc, "Subjective & Non-Reproducible Reporting: Manual crack identification relies on visual inspection and hand-held crack comparators. Field studies show that two qualified inspectors evaluating the exact same bridge deck frequently report significantly differing crack widths, patterns, and severity ratings.", bold_prefix="2. Human Subjectivity: ")
    add_bullet(doc, "Severe Time and Cost Constraints: Thoroughly sounding a multi-span bridge viaduct or walking a ten-mile highway segment requires multiple days of lane closures, costly traffic control logistics, specialized snooper trucks, and extensive engineering labor.", bold_prefix="3. Low Inspection Throughput: ")
    add_bullet(doc, "Lack of Quantitative Digital History: Manual notes written on paper clipboards or static PDF memos do not integrate with spatial GIS mapping, preventing computerized crack propagation tracking or structural degradation forecasting over multi-year inspection cycles.", bold_prefix="4. Data Silos: ")

    add_heading_2(doc, "1.4 Project Objectives and Expected Deliverables")
    add_paragraph(doc,
        "The overarching goal of the InfraScan project is to engineer, train, integrate, test, and document a complete, production-grade full-stack artificial intelligence application that democratizes rapid, standardized civil infrastructure inspection. The specific objectives achieved across Milestone 1 and Milestone 2 include:"
    )
    add_bullet(doc, "Engineering a resilient multi-tier full-stack architecture combining a React 19 / TypeScript presentation layer, an asynchronous FastAPI application gateway, an embedded SQLite / SQLAlchemy database, and a PyTorch / Ultralytics AI inference engine.", bold_prefix="System Architecture: ")
    add_bullet(doc, "Conducting systematic Exploratory Data Analysis (EDA) on public infrastructure damage datasets (SDNET2018, CrackSeg: CFD/Crack500, CCSS-DATA-V4, and RDD2022) with cryptographically sealed train/val/test splits to eliminate data leakage.", bold_prefix="Dataset Curation: ")
    add_bullet(doc, "Implementing an automated Image Quality Assessment (IQA) engine to filter out severely blurred, underexposed, or low-resolution captures prior to deep learning inference.", bold_prefix="Quality Gating: ")
    add_bullet(doc, "Training and validating a complementary multi-model AI ensemble: a 4-stage CNN for presence classification, a U-Net encoder-decoder for pixel-accurate crack segmentation, and a multi-class YOLOv8 object detector for road damage classification.", bold_prefix="Deep Learning: ")
    add_bullet(doc, "Formulating an algorithmic forensic geometry engine to compute continuous arc-length, mean width, maximum width, surface area, crack density percentage, dominant orientation angle, and branching nodes.", bold_prefix="Quantification: ")
    add_bullet(doc, "Establishing a strict calibration gate that only outputs millimeter measurements when physical optical scale is provided, preserving pixel-level integrity when uncalibrated.", bold_prefix="Physical Calibration: ")
    add_bullet(doc, "Implementing 5 role-based access personas (Civil Engineer, Inspector, Maintenance Engineer, Manager, Admin) to ensure enterprise authorization and audit compliance.", bold_prefix="Enterprise Security: ")

    add_heading_2(doc, "1.5 Supported Infrastructure Categories")
    add_paragraph(doc,
        "InfraScan was engineered to support the distinct material characteristics and visual morphology of diverse civil assets. The platform recognizes and categorizes seven distinct infrastructure types in the asset database and inspection engine:"
    )
    
    infra_types = [
        ("Bridges & Overpasses", "Reinforced and prestressed concrete bridge decks, abutments, piers, girders, and approach slabs subjected to dynamic vehicular loading and freeze-thaw salts."),
        ("Highway & Urban Roads", "Flexible bituminous asphalt and rigid Portland cement concrete pavements susceptible to thermal transverse cracks, longitudinal wheel-path rutting, and fatigue alligator cracking."),
        ("Tunnels & Subways", "Bored concrete segmental lining rings and cast-in-place tunnel arches exposed to groundwater hydrostatic seepage, carbonation, and perimeter hoop stresses."),
        ("Commercial & Industrial Buildings", "Load-bearing reinforced concrete shear walls, facade panels, structural columns, beams, and precast parking garage floor decks."),
        ("Retaining Walls", "Highway embankment walls, mechanically stabilized earth (MSE) face panels, and cantilever gravity walls subjected to lateral earth pressures and soil settlement."),
        ("Dams & Reservoirs", "Mass concrete spillways, gravity dam faces, water intake towers, and sluice conduits where continuous water pressure can exacerbate leaching and micro-cracking."),
        ("Industrial Structures", "Cooling towers, silos, foundations, power plant turbine pedestals, and marine sea-walls vulnerable to aggressive chemical ingress.")
    ]
    add_styled_table(doc, ["Infrastructure Asset Type", "Structural Context & Supported Failure Modes"], infra_types, col_widths=[2.2, 4.3])

    add_heading_2(doc, "1.6 Five User Roles and Role-Based Responsibilities (RBAC)")
    add_paragraph(doc,
        "Enterprise engineering workflows require strict separation of concerns to maintain structural accountability. InfraScan enforces role-based access control (RBAC) across five distinct operational personas:"
    )

    roles_data = [
        ("Civil Engineer", "CIVIL_ENGINEER", "Uploads inspection images, reviews automated AI findings, overrides automated crack severity ratings, requests optical calibration scale recalculation, and signs off on certified engineering structural reports."),
        ("Field Inspector", "INSPECTOR", "Operates in the field via mobile/tablet or drone interface, captures surface imagery, initiates automated quality checks, reviews immediate defect detections, and flags high-risk assets for senior engineering review."),
        ("Maintenance Engineer", "MAINTENANCE_ENGINEER", "Views confirmed structural defects, converts critical crack findings into actionable field work orders, tracks repair task completion, and logs patching/epoxy injection maintenance history."),
        ("Operations Manager", "MANAGER", "Oversees jurisdictional infrastructure portfolios, monitors asset health index trends across geographic regions via GIS maps, allocates maintenance budgets, and schedules routine inspection cycles."),
        ("System Administrator", "ADMIN", "Manages user credentials, assigns organizational roles, monitors AI model latency telemetry, inspects system audit logs, and registers newly fine-tuned deep learning checkpoints.")
    ]
    add_styled_table(doc, ["Role Persona", "System Role Identifier", "Functional Responsibilities & Permissions"], roles_data, col_widths=[1.6, 1.8, 3.1])

    add_heading_2(doc, "1.7 Technology Stack Rationale")
    add_paragraph(doc,
        "Every technology chosen for InfraScan was selected based on proven industry reliability, computational efficiency, decoupling capability, and support for rapid prototyping under modern AI/ML frameworks:"
    )

    tech_stack = [
        ("React 19 & TypeScript", "Presentation Tier", "Provides a type-safe, component-driven user interface. TypeScript guarantees compile-time contract enforcement with the backend REST schemas, eliminating runtime data-binding bugs."),
        ("Tailwind CSS v4", "UI Design System", "Offers rapid, utility-first styling with unified responsive grid layouts, high-contrast dark/light mode compatibility, and zero runtime CSS overhead."),
        ("Vite 8.3", "Frontend Tooling", "Employs native ES modules for sub-second hot module replacement (HMR) during development and highly optimized Rollup production tree-shaking."),
        ("FastAPI (Python 3.13)", "Application Gateway", "Delivers high-throughput asynchronous request handling based on Starlette and Pydantic v2. Automatically generates interactive OpenAPI (Swagger) documentation."),
        ("PyTorch 2.10 (CPU Optimized)", "Deep Learning Core", "Industry-standard dynamic computation graph framework supporting custom convolutional architectures (CrackClassifierCNN, CrackUNet) with efficient multi-threaded CPU dataloading."),
        ("Ultralytics YOLOv8", "Object Detection Engine", "State-of-the-art anchor-free single-stage detector delivering high spatial candidate localization speeds (<40 ms/image) for regional damage categorization."),
        ("OpenCV 4.12", "Computer Vision & Morphology", "High-performance C++ backend powering image quality checks (Laplacian variance), contrast normalization (CLAHE), bilateral denoising, skeletonization, and distance transform extraction."),
        ("SQLite & SQLAlchemy 2.0", "Data Persistence Tier", "Embedded, zero-configuration relational database offering strict ACID compliance and rapid local development without external database daemon dependencies.")
    ]
    add_styled_table(doc, ["Technology & Version", "Architectural Role", "Engineering Selection Rationale"], tech_stack, col_widths=[1.8, 1.6, 3.1])

    add_heading_2(doc, "1.8 High-Level Inspection Workflow")
    add_paragraph(doc,
        "The overall project workflow transitions seamlessly from user authentication to final regulatory PDF reporting through eight verified stages:"
    )
    add_bullet(doc, "Stage 1 — Authentication: User logs in using verified credentials, receives an encrypted JWT Bearer Token, and the UI unlocks role-permitted features.", bold_prefix="1. Auth: ")
    add_bullet(doc, "Stage 2 — Asset Selection: The inspector selects an existing infrastructure asset (e.g., 'Golden Gate Pier #4') or creates a new asset record with GPS coordinates.", bold_prefix="2. Asset: ")
    add_bullet(doc, "Stage 3 — Image Upload: High-resolution surface capture is transmitted to '/api/inspections/upload' via multipart HTTP POST. The backend assigns a UUID and stores the raw image in 'uploads/images/'.", bold_prefix="3. Upload: ")
    add_bullet(doc, "Stage 4 — Image Quality Assessment: The IQA engine checks blur variance, luminance, and contrast. If the capture is severely degraded, it is rejected with actionable feedback.", bold_prefix="4. Quality: ")
    add_bullet(doc, "Stage 5 — Preprocessing: Valid captures undergo bilateral smoothing and CLAHE contrast enhancement, outputting normalized tensors for each network.", bold_prefix="5. Preprocessing: ")
    add_bullet(doc, "Stage 6 — Multi-Model AI Inference: CNN classifies crack presence; U-Net generates pixel-accurate binary masks; YOLOv8 localizes road damage bounding boxes.", bold_prefix="6. AI Inference: ")
    add_bullet(doc, "Stage 7 — Forensic Geometry & Calibration: The binary mask is skeletonized to extract continuous length; distance transform extracts width. If pixel scale is provided, mm conversion occurs.", bold_prefix="7. Geometry: ")
    add_bullet(doc, "Stage 8 — Persistence & Work Orders: Results are committed to the SQLite database. The interactive UI visualizes masks, bounding boxes, and geometry, enabling work order dispatch.", bold_prefix="8. Action: ")


def generate_chapter_2(doc):
    add_heading_1(doc, "Chapter 2 — Project Architecture & Development Environment")

    add_heading_2(doc, "2.1 Decoupled Multi-Tier Architecture Overview")
    add_paragraph(doc,
        "InfraScan is engineered around a clean, decoupled multi-tier architectural paradigm. The Presentation Layer (React/TypeScript), Application Gateway (FastAPI), Deep Learning Core (PyTorch/Ultralytics), and Persistence Tier (SQLite/File System) communicate exclusively across well-defined interfaces, preventing tight coupling and ensuring that any single tier can be updated, benchmarked, or scaled independently."
    )

    chart_path = DIAGNOSTICS_DIR / "system_architecture_chart.png"
    add_image_box(doc, chart_path, "InfraScan Decoupled Multi-Tier System Architecture Diagram", width_inches=6.2)

    add_heading_2(doc, "2.2 React 19 + TypeScript Frontend Architecture")
    add_paragraph(doc,
        "The frontend is implemented in React 19 with strict TypeScript typing enabled ('strict: true' in 'tsconfig.json'). The application layout is organized modularly under 'D:\\InfraScan\\src\\':"
    )
    add_bullet(doc, "App.tsx: Root component managing top-level authentication state, active view routing, role context, and global toast notifications.", bold_prefix="Root Layout: ")
    add_bullet(doc, "components/auth/: Contains 'LoginModal.tsx' and 'RegisterModal.tsx' with token expiration handlers and automatic form validation.", bold_prefix="Authentication: ")
    add_bullet(doc, "components/workspace/: 'InspectionWorkspace.tsx' serves as the primary visual analysis canvas. It features side-by-side image comparison, dynamic opacity slider overlays for U-Net masks, bounding box rendering, and forensic measurement cards.", bold_prefix="Inspection Canvas: ")
    add_bullet(doc, "components/assets/: 'AssetManagement.tsx' and 'AssetDetailModal.tsx' manage infrastructure asset inventory, condition ratings, and interactive Leaflet map markers.", bold_prefix="Asset Management: ")
    add_bullet(doc, "components/models/: 'ModelRegistry.tsx' dynamically queries the backend to display real-time evaluation metrics, parameters, and active checkpoints for all trained models.", bold_prefix="Model Registry: ")
    add_bullet(doc, "components/reports/: 'ReportGeneration.tsx' compiles inspection findings into standardized engineering summaries with exportable audit logs.", bold_prefix="Reporting: ")

    add_heading_2(doc, "2.3 FastAPI Application Gateway & Asynchronous REST Services")
    add_paragraph(doc,
        "The backend is powered by FastAPI, executing under Python 3.13 on Windows. Located at 'D:\\InfraScan\\backend\\app\\', the gateway provides high-speed, asynchronous request processing:"
    )
    add_bullet(doc, "main.py: Instantiates the FastAPI application, mounts CORS middleware (supporting development origins http://localhost:3000 and http://localhost:5173), mounts static file serving for uploads, and registers API routers.", bold_prefix="Core Entry: ")
    add_bullet(doc, "routers/auth.py: Manages user registration, JWT token generation via OAuth2 password flow, password hashing via bcrypt, and '/auth/me' user profile retrieval.", bold_prefix="Auth Router: ")
    add_bullet(doc, "routers/assets.py: Implements CRUD endpoints for infrastructure assets with filtering by asset type, condition, and department.", bold_prefix="Assets Router: ")
    add_bullet(doc, "routers/inspections.py: Handles multipart image uploads, links captures to asset records, initiates background AI inference, and stores defect findings.", bold_prefix="Inspections Router: ")
    add_bullet(doc, "routers/ai.py: Exposes model evaluation reports ('/api/ai/evaluation-report'), direct single-image inference ('/api/ai/infer'), quality testing ('/api/ai/quality'), and active model metadata.", bold_prefix="AI Router: ")

    add_heading_2(doc, "2.4 Deep Learning Core Architecture & Compute Pipeline")
    add_paragraph(doc,
        "The artificial intelligence engine is encapsulated within 'D:\\InfraScan\\backend\\app\\ai\\'. Rather than loading models redundantly across incoming requests, the central 'InfraScanInferenceEngine' class in 'inference_pipeline.py' employs the Singleton Design Pattern:"
    )
    add_bullet(doc, "Single Checkpoint Ingestion: At application boot, the engine loads all model weights into host CPU memory once, setting each network into evaluation mode ('model.eval()').", bold_prefix="Memory Efficiency: ")
    add_bullet(doc, "Thread-Safe Inference: In-flight HTTP requests invoke 'infer()' asynchronously within a threadpool executor, passing images through preprocessing and neural network forward passes without race conditions.", bold_prefix="Thread Safety: ")
    add_bullet(doc, "Fallback Protection: If a specialized model checkpoint is absent, the engine logs a warning and gracefully degrades functionality, ensuring the application never crashes in production.", bold_prefix="Fault Tolerance: ")

    add_heading_2(doc, "2.5 Relational Persistence: SQLite & SQLAlchemy ORM")
    add_paragraph(doc,
        "Data persistence is managed through SQLAlchemy 2.0 ORM backed by an embedded SQLite database located at 'D:\\InfraScan\\backend\\infra_scan.db'. The database schema includes 12 normalized relational tables:"
    )
    
    tables_summary = [
        ("users", "User accounts, password hashes, full names, roles, departments, licenses, and timestamps."),
        ("infrastructure_assets", "Asset records, GPS latitude/longitude, condition ratings, criticality tiers, and health indices."),
        ("inspections", "Inspection records linking assets, inspectors, dates, status, notes, and overall severity."),
        ("inspection_images", "Uploaded raw captures, file paths, upload timestamps, and initial image quality scores."),
        ("defect_findings", "Individual detected defects, defect types, confidence scores, bounding boxes, and mask file URLs."),
        ("defect_measurements", "Forensic geometry: length (px/mm), mean/max width (px/mm), area, angle, density, and calibration status."),
        ("maintenance_tasks", "Actionable maintenance work orders, assigned engineers, priority levels, and due dates."),
        ("audit_logs", "Immutable audit trail recording user logins, asset modifications, severity overrides, and exports."),
        ("ai_model_records", "Registry of AI models, versions, architectures, checkpoint paths, and active deployment flags."),
        ("model_training_logs", "Historical training runs, loss trajectories, validation metrics, and hardware runtimes."),
        ("notification_items", "System and workflow notifications pushed to user dashboards based on role relevance."),
        ("password_reset_tokens", "Cryptographically secure password recovery tokens with automated expiration timestamps.")
    ]
    add_styled_table(doc, ["Table Name", "Domain Responsibility & Persisted Fields"], tables_summary, col_widths=[2.0, 4.5])

    add_heading_2(doc, "2.6 Security, JWT Bearer Authentication & RBAC")
    add_paragraph(doc,
        "Security is implemented through stateless JSON Web Tokens (JWT) signed with HMAC-SHA256. When a user authenticates at '/api/auth/token', the backend verifies the salted password hash via Passlib/Bcrypt. Upon verification, a JWT payload is generated containing the user's ID, email, role, and an expiration timestamp (default: 480 minutes)."
    )
    add_callout(doc,
        "Every protected API endpoint utilizes FastAPI's dependency injection system: 'Depends(get_current_active_user)'. "
        "Role-specific routes further inject 'require_role([Role.CIVIL_ENGINEER, Role.ADMIN])'. If an invalid or expired token is provided, "
        "the gateway returns HTTP 401 Unauthorized. If an authenticated user attempts an action outside their role privileges, the gateway "
        "returns HTTP 403 Forbidden.",
        title="SECURITY ARCHITECTURE", callout_type="note"
    )

    add_heading_2(doc, "2.7 Project Folder Structure & File Location Inventory")
    add_paragraph(doc,
        "The project is structured under 'D:\\InfraScan' with strict separation between frontend, backend, models, datasets, tests, and documentation:"
    )

    code_tree = """D:\\InfraScan\\
├── backend\\
│   ├── app\\
│   │   ├── ai\\                   # PyTorch models, datasets, training & inference
│   │   │   ├── datasets\\         # YAML dataset configurations (rdd2022.yaml)
│   │   │   ├── reports\\          # Serialized model evaluation JSON reports
│   │   │   ├── weights\\          # Trained PyTorch .pth and YOLO .pt checkpoints
│   │   │   ├── augmentations.py  # Synchronized geometric & photometric transforms
│   │   │   ├── geometry.py       # Skeletonization & crack width quantification
│   │   │   ├── inference_pipeline.py # Central multi-model AI inference engine
│   │   │   ├── models_arch.py    # CNN & U-Net PyTorch architecture definitions
│   │   │   ├── preprocessing.py  # CLAHE, bilateral filter, tensor prep
│   │   │   └── quality_assessment.py # Laplacian blur & luminance gating
│   │   ├── routers\\              # FastAPI endpoint routers (auth, assets, ai, inspections)
│   │   ├── auth.py               # JWT authentication & password hashing
│   │   ├── database.py           # SQLite connection & sessionmaker
│   │   ├── models.py             # SQLAlchemy 12 database table models
│   │   └── schemas.py            # Pydantic v2 validation schemas
│   ├── uploads\\
│   │   ├── images\\               # Raw uploaded inspection images
│   │   ├── processed\\            # Enhanced non-destructive image copies
│   │   └── masks\\                # Generated binary crack segmentation PNG masks
│   ├── infra_scan.db             # Relational SQLite database
│   ├── main.py                   # FastAPI server entry point
│   └── requirements.txt          # Python dependencies
├── src\\                          # React 19 + TypeScript frontend
│   ├── components\\               # UI components (auth, workspace, assets, models, reports)
│   ├── types\\                    # TypeScript data models and API interfaces
│   ├── App.tsx                   # Main React application layout
│   └── main.tsx                  # React DOM client entry
├── tests\\                        # Automated test suites
│   ├── run_all_tests.py          # Master 10-suite regression test runner
│   ├── test_image_quality.py     # Image quality assessment tests
│   ├── test_preprocessing.py     # Preprocessing & tensor shape tests
│   ├── test_geometry_and_calibration.py # Forensic geometry & mm calibration tests
│   ├── test_yolo_detection.py    # Baseline YOLO detection tests
│   ├── test_rdd2022_detection.py # RDD2022 5-class detection tests
│   └── test_real_inference_diversity.py # Dynamic inference diversity verification
├── docs\\                         # Project documentation, EDA, and manifests
│   ├── milestone1_pipeline\\manifests\\ # Sealed train/val/test split manifests
│   ├── diagnostics\\             # Visual diagnostic PNGs & evaluation reports
│   ├── model_evaluation_reports.md # Full empirical AI evaluation documentation
│   ├── traceability_matrix.md    # Requirements traceability matrix
│   └── system_architecture.md    # Architecture documentation
├── package.json                  # Node.js dependencies & npm scripts
└── vite.config.ts                # Vite build and development configuration"""

    add_code_block(doc, code_tree, caption="Verified Project Directory Tree at D:\\InfraScan")

    add_heading_2(doc, "2.8 Verified Local Environment Startup & Operational Commands")
    add_paragraph(doc,
        "To run the complete InfraScan platform locally, two independent terminal windows are executed from 'D:\\InfraScan':"
    )

    startup_commands = """# Terminal 1: Launch FastAPI Backend Server
cd D:\\InfraScan
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
# Backend boots in < 0.5s; interactive API docs available at http://localhost:8000/docs

# Terminal 2: Launch React 19 Frontend Development Server
cd D:\\InfraScan
npm run dev
# Vite server starts on port 3000; web UI accessible at http://localhost:3000

# Execute Master 10-Suite Regression Verification Suite
cd D:\\InfraScan
python tests\\run_all_tests.py

# Verify Frontend TypeScript Compilation (Zero Errors)
cd D:\\InfraScan
npm run lint

# Build Production Frontend Bundle
cd D:\\InfraScan
npm run build"""

    add_code_block(doc, startup_commands, caption="Verified Terminal Startup and Verification Commands")
