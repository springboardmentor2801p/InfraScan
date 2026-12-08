# InfraScan Cloud Deployment Assessment & Reference Configuration

## 1. Environment Distinction
- **Local Development**: `uvicorn app.main:app --port 8000` + `npm run dev` on port `3000`.
- **Local Docker Compose (ACTIVE & VERIFIED)**: Two-container stack (`infrascan-frontend` Nginx on `:3000`, `infrascan-backend` FastAPI/PyTorch on `:8000`) with bind-mounted SQLite (`./backend/infra_scan.db`), uploads (`./backend/uploads`), and static assets (`./public/assets`).
- **Remote Cloud Deployment (NOT PROVISIONED)**: While `gcloud` CLI is present on the host (`project: earnest-reactor-442101-k1`), live cloud infrastructure provisioning (Cloud Run / Managed PostgreSQL / Cloud Storage bucket / IAM Secret Manager / Billing verification) has **not** been executed in this audit, so no external cloud URL is claimed.

## 2. Production Cloud Architecture Requirements
1. **Managed Relational Database**: Migrate `DATABASE_URL` from local file SQLite to Managed PostgreSQL / Cloud SQL (or AlloyDB) to support horizontal scaling and concurrent writes.
2. **Object Storage for Inspection Media**: Persist `/uploads`, `/uploads/processed`, `/uploads/masks`, `/uploads/explainability`, and `/uploads/repairs` to GCS / S3 instead of ephemeral container local disk.
3. **Secrets Management**: Store `INFRASCAN_JWT_SECRET`, database credentials, and optional `INFRABOT_API_KEY` in Google Secret Manager / AWS Secrets Manager (never in `.env` committed to source control).
4. **Compute Sizing**: Allocate at least `4 vCPU` and `4 GiB RAM` (or GPU node pool for concurrent high-throughput YOLO + U-Net + ResNet18 batches) with startup probe on `GET /health`.
5. **Transport Security**: Terminate TLS 1.3 via Cloud Load Balancer / Cloud Run HTTPS ingress and restrict `CORS_ORIGINS` strictly to the production frontend domain.

## 3. Remaining Steps to Provision on Google Cloud Run
```bash
# 1. Build & push container images to Artifact Registry
gcloud builds submit --tag gcr.io/<PROJECT_ID>/infrascan-backend ./backend
gcloud builds submit --tag gcr.io/<PROJECT_ID>/infrascan-frontend .

# 2. Deploy Cloud Run services with Secret Manager bindings and >= 4GiB RAM
gcloud run deploy infrascan-backend --image gcr.io/<PROJECT_ID>/infrascan-backend --memory 4Gi --cpu 2 --port 8000
```
