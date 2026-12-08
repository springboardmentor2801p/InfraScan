# InfraScan deployment guide (readiness draft)

Status: **not yet deployment verified**. This guide records the current local Compose path. It is not evidence that images or containers have run.

## Preconditions

- Docker Desktop Linux engine available (`docker info` succeeds).
- User has reviewed the production data-protection and migration plan.
- Use an isolated database named `infrascan_container` for a local smoke run. Never use `InfraScan_db` or `InfraScan_validation_db` in a production container test.
- CNN classifier remains an experimental release blocker; do not use outputs as safety-critical decisions.
- The parent `.gitignore` excludes model weight files. Provision approved checkpoints through an authorized artifact channel, verify their SHA-256 values, and ensure the classifier is independently release-approved before packaging. Never copy the experimental candidate into the production checkpoint location.

## Local isolated smoke setup

1. From the application root, copy `.env.example` to `.env`.
2. Replace both placeholder secrets with different, randomly generated values stored securely. Keep `.env` private; do not paste it into logs or tickets. Keep `POSTGRES_DB=infrascan_container` for the smoke environment.
3. Validate configuration without printing expanded values: `docker compose config --quiet`.
4. Build and start: `docker compose up --build -d`.
5. Check health without dumping environment: `docker compose ps` and `docker compose logs --tail 100 backend frontend db` (review logs before sharing).
6. Open `http://localhost:8080`, verify login, role access, upload/inference, reports, and health. Complete the Docker runtime test matrix before calling this deployment verified.
7. Stop services with `docker compose down`. This preserves named database and upload volumes. Do not use `-v` unless deliberate deletion is approved.

## Production requirements still open

- HTTPS at a reviewed reverse proxy or ingress; compose itself serves HTTP.
- Production-origin CORS allowlist when cross-origin access is used.
- Managed database and externally injected secrets; no local development secrets.
- Versioned database migration with backup/restore and rollback procedure. Current container startup invokes `create_all`; do not treat it as a production migration system.
- Dependency vulnerability scan for Python packages, rate limits, structured logs/monitoring and resource limits.
- Persistent, access-controlled upload storage with tested recovery.
- Docker build/health/runtime tests on the target Linux engine.
- A repeatable, access-controlled model-artifact provisioning process; a fresh Git checkout may not include any weights.
- Independent CNN evaluation, expert data review and explicit model promotion decision.

### Authentication throttling and HTTPS edge

- The API supports a shared login-attempt window when `AUTH_LOGIN_REDIS_URL` points to a protected Redis service. Set `AUTH_LOGIN_MAX_FAILURES` (default `8`) and `AUTH_LOGIN_WINDOW_SECONDS` (default `300`) consistently across workers. The Redis client uses atomic sorted-set operations; the counter key contains only a digest of normalized account identifier and client IP. Successful authentication clears that account/IP bucket. If Redis is configured but unavailable, login returns HTTP 503 rather than silently falling back to worker-local counters. Without `AUTH_LOGIN_REDIS_URL`, the existing in-process limiter is suitable only for single-worker use.
- Provision Redis with network isolation, authentication/ACL, TLS where traffic crosses hosts, persistence/availability appropriate to the deployment, and a service-specific credential. Do not put the Redis URL in source control or log it. The application dependency is `redis>=5,<6`.
- `frontend/nginx.https.conf` is a deployment template, not a live TLS test. Mount an authorized full chain and private key at `/etc/nginx/tls/fullchain.pem` and `/etc/nginx/tls/privkey.pem`, restrict key permissions, and automate renewal plus Nginx reload with the selected certificate manager. It redirects port 80 to HTTPS, permits TLS 1.2/1.3, and sends HSTS only on HTTPS. Set the actual DNS `server_name`; keep backend port 8000 private. Do not enable HSTS preload until the domain and all subdomains are permanently HTTPS.
- The current frontend stores bearer tokens in `localStorage`, not cookies. `Secure`, `HttpOnly`, and `SameSite` cookie attributes therefore do not apply; HTTPS is still mandatory to protect bearer tokens in transit. Moving tokens to cookies requires a separate CSRF/session design and is not included here.
- If TLS terminates at a separate ingress rather than this Nginx, configure that ingress to redirect HTTP, set HSTS on HTTPS responses, and forward scheme/client headers only through a trusted proxy path. Do not trust arbitrary client-supplied forwarded headers. Live TLS validation remains blocked until a staging HTTPS endpoint is available.

## Rollback notes

For an application-only rollback, redeploy the last verified image digest while preserving the database and upload volumes. If a schema migration has been applied, use its reviewed rollback or restore a verified database backup; do not assume older application code is compatible with a newer schema. No rollback rehearsal has been performed yet.

## Release evidence update — 2026-11-29

Current verdict: **PARTIALLY COMPLETED — NOT READY**. Docker Desktop's Linux engine pipe was unavailable, so no image build or container start was completed. A read-only query confirmed the local validation DB name `InfraScan_validation_db`; it was not used for container execution. The current backend full suite stalled at the administrator user-management/self-protection test; the frontend build and ML suite passed. See `deliverables/InfraScan_Docker_and_Deployment_Guide.pdf` and `ml/outputs/final_project_completion_status_20261129.md` for complete release evidence. Do not deploy until the runtime, credentials/acceptance, security and model validation gates are cleared.
