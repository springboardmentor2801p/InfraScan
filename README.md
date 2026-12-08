# InfraScan – AI-Powered Crack & Damage Assessment for Civil Infrastructure

InfraScan is an AI-powered civil infrastructure inspection and damage assessment platform built with **Flask** (Python 3.11, Gunicorn, SQLAlchemy, Flask-Login, ReportLab, OpenPyXL), **PostgreSQL**, an **Nginx** frontend gateway, and deep learning inference pipelines trained on:

1. **SDNET2018** – Concrete crack classification (`CrackCNN` in `backend/model_training/train_model.py`, weights at `backend/model_training/best_crack_model.pth`).
2. **RDD2022** – Road damage detection (`YOLO11n` at `backend/models/yolo11n_crack_detection.pt`) and damage type classification (`ResNet18` at `backend/models/rdd2022_crack_type_resnet18.pth`).
3. **Crack500** – Pixel-level crack segmentation (`U-Net` at `backend/models/unet_crack_segmentation.pth`) with geometry extraction, damage severity estimation, and Explainable AI visualizations (Grad-CAM & Captum).
•	SDNET2018: https://digitalcommons.usu.edu/all_datasets/48/
•	RDD2022: https://doi.org/10.6084/m9.figshare.21431547
•	Crack500: https://www.kaggle.com/datasets/pauldavid22/crack50020220509t090436z001
---

## Docker Architecture

| Service | Container Name | Technology | Port | Purpose |
| --- | --- | --- | --- | --- |
| `frontend` | `infrascan-frontend` | Nginx (`nginx:1.27-alpine`) | `3000 -> 80` | Serves `frontend/index.html` and reverse-proxies API/web routes to `backend:5000` |
| `backend` | `infrascan-backend` | Python 3.11 + Flask + Gunicorn | `5000 -> 5000` | Web UI, REST APIs, authentication, and AI/ML inference pipelines |
| `db` | `infrascan-db` | PostgreSQL (`postgres:16-alpine`) | `5432` (internal) | Persistent relational database storage |

Persistent Docker volumes:
- `postgres_data` → `/var/lib/postgresql/data` (PostgreSQL database)
- `infrascan_uploads` → `/app/backend/uploads` (uploaded inspection images)
- `infrascan_processed` → `/app/backend/processed_images` (preprocessed arrays, YOLO detections, U-Net masks, overlays, Grad-CAM/Captum outputs)
- `infrascan_repair_photos` → `/app/backend/repair_photos` (maintenance repair photos)
- `infrascan_instance` → `/app/backend/instance` (instance storage)
- `infrascan_data` → `/app/backend/data` (`damage_locations.json` mapping store)

> **Note:** Complete raw training datasets under `datasets/`, training runs under `runs/`, and EDA outputs under `eda_results/` are excluded from the Docker image via `.dockerignore`. Only the trained model weights and inference modules are packaged into the backend container.

---

## Docker Guide (Windows PowerShell)

### 1. Prerequisites

- **Windows 10 / 11** (64-bit) with WSL 2 enabled.
- **Docker Desktop for Windows** (with Docker Engine and Docker Compose v2 enabled).
- Ensure ports `3000` and `5000` are available on your machine.
- Optional: Create a `.env` file from `.env.example` before starting:

```powershell
cd C:\InfraScan_Project
Copy-Item .env.example .env
```

Verify Docker and Docker Compose are working:

```powershell
docker --version
docker compose version
```

---

### 2. How to Build the Application

Build all Docker images (`backend` and `frontend`):

```powershell
cd C:\InfraScan_Project
docker compose build
```

To force a clean rebuild without cache:

```powershell
docker compose build --no-cache
```

---

### 3. How to Start All Containers

Build (if needed) and start PostgreSQL, Backend, and Frontend in detached mode:

```powershell
cd C:\InfraScan_Project
docker compose up -d --build
```

Check container health and status:

```powershell
docker compose ps
```

Wait until `infrascan-db`, `infrascan-backend`, and `infrascan-frontend` all show `(healthy)`.

**(Optional) Create an Administrator Account:**

Public registration (`/register`) creates Inspector accounts. To create or promote an Administrator account in PostgreSQL:

```powershell
docker compose exec backend python create_admin.py
```

---

### 4. How to Stop Containers

Stop and remove running containers (while **preserving** database records, uploaded images, and generated AI results in Docker volumes):

```powershell
cd C:\InfraScan_Project
docker compose down
```

To pause/stop containers without removing them:

```powershell
docker compose stop
```

> **Warning:** Do **not** run `docker compose down -v` unless you intentionally want to delete all database data and uploaded/processed image volumes.

---

### 5. How to Restart Containers

Restart all running services:

```powershell
cd C:\InfraScan_Project
docker compose restart
```

Restart a single service (for example, `backend`):

```powershell
docker compose restart backend
```

---

### 6. How to View Logs

View live logs from all containers:

```powershell
cd C:\InfraScan_Project
docker compose logs -f
```

View recent logs for a specific service:

```powershell
docker compose logs --tail=100 -f backend
docker compose logs --tail=100 -f frontend
docker compose logs --tail=100 -f db
```

---

### 7. How to Access the Frontend and Backend

Once all containers are healthy:

- **Frontend Gateway (Nginx):** [http://localhost:3000](http://localhost:3000)
  - Displays the InfraScan status check page (`frontend/index.html`) verifying backend connectivity via `/health`.
  - Also proxies full application routes such as [http://localhost:3000/login](http://localhost:3000/login), [http://localhost:3000/upload](http://localhost:3000/upload), and `/api/*`.
- **Backend Web App & API (Flask + Gunicorn):** [http://localhost:5000](http://localhost:5000)
  - Login / Web UI: [http://localhost:5000/login](http://localhost:5000/login)
  - Health Check: [http://localhost:5000/health](http://localhost:5000/health)
  - API Connectivity Check: [http://localhost:5000/api/test](http://localhost:5000/api/test)

Quick PowerShell health verification:

```powershell
Invoke-RestMethod http://localhost:3000/health
Invoke-RestMethod http://localhost:5000/health
```

---

### 8. Troubleshooting Common Errors

1. **Docker daemon is not running (`error during connect ... dockerDesktopLinuxEngine`)**
   - Start **Docker Desktop** from the Windows Start menu and wait until the engine status shows *Running*, then re-run `docker compose up -d`.

2. **Port `3000` or `5000` is already in use**
   - Check what process is listening on the port:
     ```powershell
     Get-NetTCPConnection -LocalPort 3000,5000 -State Listen -ErrorAction SilentlyContinue
     ```
   - Either stop the conflicting process or change `FRONTEND_PORT` / `BACKEND_PORT` in `.env` (for example, `FRONTEND_PORT=3001`) and run `docker compose up -d`.

3. **Backend stuck in `starting` or fails database connection**
   - Inspect backend and database logs:
     ```powershell
     docker compose logs --tail=100 db
     docker compose logs --tail=100 backend
     ```
   - Verify `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `INFRASCAN_DATABASE_URI` match in `.env`. Note that PostgreSQL only initializes `POSTGRES_USER`/`POSTGRES_PASSWORD` on the first creation of `postgres_data`.

4. **Slow first build or PyTorch download timeout**
   - The `backend` image installs CPU-only PyTorch (`torch==2.14.1+cpu`, `torchvision==0.29.1+cpu`). Ensure a stable internet connection and re-run:
     ```powershell
     docker compose build backend
     ```

5. **Image upload returns `413 Request Entity Too Large` or `504 Gateway Time-out`**
   - The application enforces a 5 MB upload limit (`MAX_CONTENT_LENGTH` in `backend/app.py`), and `frontend/nginx.conf` allows up to 15 MB with a 300-second proxy read timeout for CPU AI inference. Keep uploaded images under 5 MB.

6. **Inspecting the PostgreSQL database directly**
   - Open an interactive `psql` shell or check tables:
     ```powershell
     docker compose exec db psql -U infrascan -d infrascan -c "\dt"
     ```

7. **Resetting everything (containers + volumes) for a clean start**
   - Only run if you want to wipe all persisted database data and uploaded files:
     ```powershell
     docker compose down -v
     docker compose up -d --build
     ```
