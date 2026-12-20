# EventOps AI — Local Demo Launcher (Windows PowerShell)
$ErrorActionPreference = "Stop"

$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Write-Host "=== EventOps AI Isolated Demo Launcher ===" -ForegroundColor Cyan

# Force explicit demo mode; clear production secrets from child env
$env:APP_ENV = "demo"
$env:DEMO_MODE = "true"
$env:DATABASE_URL = ""
$env:PINECONE_API_KEY = ""
$env:PINECONE_INDEX_NAME = ""
$env:HF_TOKEN = ""
$env:NEXT_PUBLIC_DEMO_MODE = "true"
$env:NEXT_PUBLIC_API_URL = "http://localhost:8000"

$BackendDir = Join-Path $RepoRoot "backend"
$FrontendDir = Join-Path $RepoRoot "frontend"
$PythonExe = Join-Path $BackendDir ".venv\Scripts\python.exe"

if (-not (Test-Path $PythonExe)) {
    Write-Error "Backend virtualenv not found at $PythonExe. Run setup first."
}

Write-Host "Initializing predictable demo fixtures..." -ForegroundColor Yellow
Push-Location $BackendDir
& $PythonExe -m app.demo.reset
Pop-Location

Write-Host "Starting FastAPI backend (port 8000) and Next.js frontend (port 3000)..." -ForegroundColor Green
Write-Host "App URL: http://localhost:3000  |  API: http://localhost:8000" -ForegroundColor Cyan
Write-Host "Stop both processes with Ctrl+C in their respective terminal windows." -ForegroundColor Gray

Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$BackendDir'; `$env:APP_ENV='demo'; `$env:DEMO_MODE='true'; `$env:DATABASE_URL=''; `$env:PINECONE_API_KEY=''; `$env:HF_TOKEN=''; & '$PythonExe' -m uvicorn app.main:app --port 8000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$FrontendDir'; `$env:NEXT_PUBLIC_DEMO_MODE='true'; `$env:NEXT_PUBLIC_API_URL='http://localhost:8000'; npm run dev"
