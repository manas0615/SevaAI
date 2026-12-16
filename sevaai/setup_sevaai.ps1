param(
    [switch]$InstallOnly,
    [switch]$RunBackend,
    [switch]$RunFrontend
)

$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Assert-Command {
    param([string]$CommandName, [string]$InstallHint)
    if (-not (Get-Command $CommandName -ErrorAction SilentlyContinue)) {
        throw "Missing required command: $CommandName. $InstallHint"
    }
}

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$backend = Join-Path $root "backend"
$frontend = Join-Path $root "frontend"

Write-Step "Validating required tools"
Assert-Command "python" "Install Python 3.11+ and ensure it is on PATH."
& python -m pip --version *> $null
if ($LASTEXITCODE -ne 0) {
    throw "Python pip module is unavailable. Reinstall Python with pip enabled."
}
& python -m venv --help *> $null
if ($LASTEXITCODE -ne 0) {
    throw "Python venv module is unavailable. Ensure standard library venv is installed."
}

if (-not (Test-Path $backend)) {
    throw "Backend directory not found: $backend"
}
$requirementsFile = Join-Path $backend "requirements.txt"
if (-not (Test-Path $requirementsFile)) {
    throw "requirements.txt not found at $requirementsFile"
}

Write-Step "Preparing backend .env"
$envExample = Join-Path $backend ".env.example"
$envFile = Join-Path $backend ".env"
if (-not (Test-Path $envExample)) {
    throw ".env.example not found at $envExample"
}
if (-not (Test-Path $envFile)) {
    Copy-Item $envExample $envFile
    Write-Host "Created backend/.env from .env.example" -ForegroundColor Yellow
} else {
    Write-Host "backend/.env already exists, keeping current values" -ForegroundColor Yellow
}

Write-Step "Preparing Python virtual environment (.venv)"
Push-Location $backend
try {
    if (Test-Path "venv") {
        Write-Host "Note: Legacy 'venv' directory detected; standardizing on '.venv'." -ForegroundColor Yellow
    }
    if (-not (Test-Path ".venv")) {
        python -m venv .venv
        if ($LASTEXITCODE -ne 0) {
            throw "Failed to create .venv virtual environment."
        }
    } else {
        Write-Host ".venv already exists, reusing existing environment" -ForegroundColor Yellow
    }

    $venvPython = Join-Path $backend ".venv\Scripts\python.exe"
    if (-not (Test-Path $venvPython)) {
        throw "Virtual environment Python not found at $venvPython"
    }

    Write-Step "Installing backend dependencies from requirements.txt"
    & $venvPython -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to install dependencies from requirements.txt."
    }

    Write-Step "Running backend syntax check"
    & $venvPython -m compileall -q app
    if ($LASTEXITCODE -ne 0) {
        throw "Backend syntax check (compileall) failed."
    }
} finally {
    Pop-Location
}

Write-Step "Setup complete"
Write-Host ""
Write-Host "Next required action:"
Write-Host "1. Open backend/.env and fill values for SECRET_KEY and GEMINI_API_KEY."
Write-Host "2. Place source PDFs in backend/data/pdfs/ then call POST /api/v1/documents/ingest."
Write-Host ""
Write-Host "Run commands:"
Write-Host "Backend:  cd backend; .\.venv\Scripts\Activate.ps1; uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"
Write-Host "Frontend: cd frontend; python -m http.server 3000"

if ($InstallOnly) {
    exit 0
}

if ($RunBackend) {
    Write-Step "Starting backend server"
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd `"$backend`"; .\.venv\Scripts\activate; uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"
}

if ($RunFrontend) {
    if (-not (Test-Path $frontend)) {
        throw "Frontend directory not found: $frontend"
    }
    Write-Step "Starting frontend static server on port 3000"
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd `"$frontend`"; python -m http.server 3000"
}
