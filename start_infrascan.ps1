$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "====================================================" -ForegroundColor Cyan
Write-Host "  INFRASCAN AI PLATFORM - FULL DOCKER LAUNCHER" -ForegroundColor Cyan
Write-Host "====================================================" -ForegroundColor Cyan

# 1. Verify Docker Engine is responsive
docker info > $null 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] Docker Desktop is not running. Start Docker Desktop and wait for 'Engine running'." -ForegroundColor Red
    exit 1
}

# 2. Disable BuildKit bake stall & start all containers
$env:COMPOSE_BAKE = "false"
Write-Host "[1/3] Building and starting InfraScan Docker containers..." -ForegroundColor Yellow
Push-Location $RootDir
docker compose up -d --build
Pop-Location

# 3. Poll /health until FastAPI + PostGIS return HTTP 200 (up to 60s)
Write-Host "[2/3] Waiting for PostGIS schema & FastAPI backend health..." -ForegroundColor Yellow
$ready = $false
for ($i = 1; $i -le 30; $i++) {
    try {
        $resp = Invoke-WebRequest -Uri "http://127.0.0.1:8000/health" -UseBasicParsing -TimeoutSec 3
        if ($resp.StatusCode -eq 200) {
            $ready = $true
            break
        }
    } catch {
        Start-Sleep -Seconds 2
    }
}

Push-Location $RootDir
docker compose ps
Pop-Location

if (-not $ready) {
    Write-Host "[ERROR] Backend did not report healthy within 60s. Run: docker compose logs --tail=40 backend" -ForegroundColor Red
    exit 1
}

Write-Host "`n[3/3] READY! All 3 containers are healthy:" -ForegroundColor Green
Write-Host "  - Web App (Frontend): http://localhost:5173/" -ForegroundColor Cyan
Write-Host "  - FastAPI Backend:    http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host "  - PostGIS (pgAdmin):  127.0.0.1:5433 (db: infrascan_db)" -ForegroundColor Cyan