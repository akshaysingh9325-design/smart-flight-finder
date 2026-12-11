# =====================================================================
# Smart Flight Finder - Local Production Deployment Script (Windows 11)
# =====================================================================

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  SMART FLIGHT FINDER - PRODUCTION DEPLOYMENT RUNNER" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# 1. Check PostgreSQL service
Write-Host "`n[1/4] Checking PostgreSQL Service..." -ForegroundColor Yellow
$pgService = Get-Service -Name *postgres* -ErrorAction SilentlyContinue | Select-Object -First 1
if ($pgService) {
    if ($pgService.Status -ne 'Running') {
        Write-Host "Starting PostgreSQL service ($($pgService.Name))..." -ForegroundColor Yellow
        Start-Service -Name $pgService.Name
    }
    Write-Host " -> PostgreSQL service is RUNNING ($($pgService.Name))." -ForegroundColor Green
} else {
    Write-Host " -> Warning: PostgreSQL service not detected automatically. Ensure your PostgreSQL is running on port 5433." -ForegroundColor Yellow
}

# 2. Build Frontend Production Bundle
Write-Host "`n[2/4] Building React Frontend for Production..." -ForegroundColor Yellow
Push-Location frontend
npm run build
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Frontend build failed!" -ForegroundColor Red
    Pop-Location
    Exit 1
}
Pop-Location
Write-Host " -> Frontend production build complete (frontend/dist)." -ForegroundColor Green

# 3. Verify Database Tables & Seed
Write-Host "`n[3/4] Verifying Database & Airport Index..." -ForegroundColor Yellow
Push-Location backend
python scripts/test_db.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "Initializing tables..." -ForegroundColor Yellow
    python scripts/import_airports.py
}
Pop-Location

# 4. Start Unified Production Server
Write-Host "`n[4/4] Starting Unified Server on http://localhost:8000..." -ForegroundColor Green
Write-Host " -> Web Application: http://localhost:8000" -ForegroundColor Cyan
Write-Host " -> Swagger API Docs: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host " -> API Health Check: http://localhost:8000/health" -ForegroundColor Cyan
Write-Host "`nPress CTRL+C anytime to stop the server.`n" -ForegroundColor DarkGray

# Launch browser
Start-Process "http://localhost:8000"

# Run FastAPI production server
Push-Location backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
Pop-Location
