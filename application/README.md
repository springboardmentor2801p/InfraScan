# InfraScan

InfraScan is a web application for infrastructure asset and inspection management, image-based damage analysis, engineering review, and maintenance follow-up. AI output is preliminary decision support and must be reviewed by a qualified person.

## Stack

- Frontend: React 19, Vite, React Router, Axios, Leaflet
- Backend: Python, FastAPI, SQLAlchemy
- Database: PostgreSQL 16
- Image processing: Pillow, NumPy, OpenCV
- AI: PyTorch, MobileNetV2 classification, U-Net segmentation, Ultralytics YOLO detection
- Containers: Docker Compose and Nginx

The current code uses PyTorch, not TensorFlow/Keras. Model weights are under `ml/models/` and are excluded from Git in this checkout; approved checkpoints must be supplied separately for full inference. Training datasets are not required to start the web application.

## Features

- Authentication and role-based access for Civil Engineer, Infrastructure Inspector, Maintenance Engineer, Infrastructure Manager, and Administrator
- Asset records, assignments, maps, inspection history, image upload, and saved analysis
- Available classification, detection, segmentation masks, pixel geometry, preliminary severity, and selected explainability outputs
- Engineering review, maintenance follow-up, dashboards, analytics, notifications, and inspection exports
- Administrator views for user/role management, audit, model inventory, and system health

## Docker Compose

Docker-related files are grouped in [`docker/`](docker/). The root `.dockerignore` stays at the repository root because Docker uses it with the root build context.

1. Install Docker Engine or Docker Desktop with Compose v2.
2. Copy `.env.example` to `.env`, then replace the database and JWT placeholders with different strong random values. Keep `.env` private.
3. From the application root, validate and start the standard local stack:

   ```powershell
   docker compose --env-file .env -f docker/docker-compose.yml config --quiet
   docker compose --env-file .env -f docker/docker-compose.yml up --build -d
   docker compose --env-file .env -f docker/docker-compose.yml ps
   ```

4. Open `http://localhost:8080`. Health is `/api/health`; Swagger is `/api/docs`.
5. Stop while preserving the database and uploads:

   ```powershell
   docker compose --env-file .env -f docker/docker-compose.yml down
   ```

The standard stack uses a separate `infrascan_container` database and named volumes. Startup creates missing SQLAlchemy tables; it is not a versioned migration system. Do not point it at a protected or production database. There are no default administrator credentials. Avoid `down -v` unless you intentionally want to delete stored database and upload data.

### Isolated validation stack

`docker/docker-compose.validation.yml` uses a separate database and named volumes and binds the UI to `127.0.0.1:18080`. It requires private `.env.docker.validation` values and the local `.docker-validation-seed-password` file. Do not commit either secret file.

```powershell
docker compose --env-file .env.docker.validation -f docker/docker-compose.validation.yml up --build -d
```

## Local development

### Backend

Use a dedicated development database and set `DATABASE_URL` and a unique `JWT_SECRET_KEY` in the local environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
python -m uvicorn main:app --reload --app-dir backend
```

The API is at `http://127.0.0.1:8000`; health is `/health` and API docs are `/docs`.

### Frontend

```powershell
cd frontend
npm ci
npm run dev
```

Vite serves the UI at `http://localhost:5173` and proxies `/api` to `http://127.0.0.1:8000`. Set `INFRASCAN_API_TARGET` to override the proxy target.

## Validation and model limits

Recorded local validation evidence dated 2026-12-04 reports 56 backend tests passed, 1 skipped, 2 warnings; five-role frontend acceptance passed with 132 responsive checks and zero overflow; and all three validation containers were healthy. These are local acceptance results, not a production security review, cloud deployment, accessibility certification, load test, or model-accuracy guarantee.

- A historical MobileNetV2 score has unresolved source/split lineage and duplicate concerns.
- A five-image YOLO probe returned zero boxes above confidence 0.20; useful localization is unverified.
- The active U-Net produced masks in runtime checks but has no supported benchmark in the reviewed evidence.
- Geometry remains in pixels without physical scale calibration; severity is preliminary triage.

## Core layout

```text
application/
├── backend/       # FastAPI application, models, RBAC, migrations, tests
├── frontend/      # React application, API client, pages, Nginx configuration
├── ml/            # Model code, checkpoints, experiments, tests
├── docker/        # Compose files and backend/frontend Dockerfiles
├── .env.example   # Placeholder environment template
├── .dockerignore  # Docker build-context exclusions
└── README.md
```

Before pushing, review `git status` and the staged file list. Do not commit `.env` files, seed secrets, local uploads, caches, or model weights unless you explicitly intend to publish them.
