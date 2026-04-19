param(
    [switch]$Setup,
    [switch]$Stop,
    [switch]$SkipRasa
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"
$AiDir = Join-Path $Root "ai-model"
$LogsDir = Join-Path $Root ".dev-logs"
$PidFile = Join-Path $LogsDir "pids.json"
$RasaPython = Join-Path $AiDir ".venv\Scripts\python.exe"
$RasaExe = Join-Path $AiDir ".venv\Scripts\rasa.exe"

function Write-Step($Message) {
    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Ensure-Logs {
    if (-not (Test-Path $LogsDir)) {
        New-Item -ItemType Directory -Force -Path $LogsDir | Out-Null
    }
}

function Start-LoggedProcess($Name, $FilePath, $ArgumentList, $WorkingDirectory) {
    Ensure-Logs
    $OutLog = Join-Path $LogsDir "$Name.out.log"
    $ErrLog = Join-Path $LogsDir "$Name.err.log"

    $process = Start-Process `
        -FilePath $FilePath `
        -ArgumentList $ArgumentList `
        -WorkingDirectory $WorkingDirectory `
        -RedirectStandardOutput $OutLog `
        -RedirectStandardError $ErrLog `
        -PassThru `
        -WindowStyle Hidden

    Write-Host "$Name started with PID $($process.Id). Logs: $OutLog / $ErrLog"
    return @{ name = $Name; pid = $process.Id; out = $OutLog; err = $ErrLog }
}

function Wait-Url($Name, $Url, $Seconds = 45) {
    Write-Host "Waiting for $Name at $Url ..."
    for ($i = 0; $i -lt $Seconds; $i++) {
        try {
            Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2 | Out-Null
            Write-Host "$Name is ready." -ForegroundColor Green
            return $true
        } catch {
            Start-Sleep -Seconds 1
        }
    }
    Write-Host "$Name did not respond within $Seconds seconds." -ForegroundColor Yellow
    return $false
}

function Stop-FromPidFile {
    if (-not (Test-Path $PidFile)) {
        Write-Host "No PID file found. Nothing to stop."
        return
    }

    $services = Get-Content $PidFile -Raw | ConvertFrom-Json
    foreach ($service in $services) {
        try {
            $process = Get-Process -Id $service.pid -ErrorAction Stop
            Write-Host "Stopping $($service.name) PID $($service.pid)"
            Stop-Process -Id $process.Id -Force
        } catch {
            Write-Host "$($service.name) was not running."
        }
    }

    Remove-Item $PidFile -Force
    Write-Host "Stopped services recorded in $PidFile."
}

if ($Stop) {
    Stop-FromPidFile
    exit 0
}

Ensure-Logs

if ($Setup) {
    Write-Step "Installing backend dependencies"
    Push-Location $BackendDir
    python -m pip install -r requirements.txt
    Pop-Location

    Write-Step "Installing frontend dependencies"
    Push-Location $FrontendDir
    npm install
    Pop-Location

    if (-not $SkipRasa) {
        Write-Step "Preparing Rasa virtual environment"
        Push-Location $AiDir
        if (-not (Test-Path $RasaPython)) {
            python -m venv .venv
        }
        & $RasaPython -m pip install --upgrade pip setuptools wheel
        & $RasaPython -m pip install -r requirements.txt

        Write-Step "Training Rasa model"
        & $RasaExe train
        Pop-Location
    }
}

$started = @()

if (-not $SkipRasa) {
    if (-not (Test-Path $RasaExe)) {
        Write-Host "Rasa is not installed in ai-model\.venv. Run this once first:" -ForegroundColor Yellow
        Write-Host 'powershell -ExecutionPolicy Bypass -File .\run-full.ps1 -Setup'
        Write-Host "Starting without Rasa, so backend will use local_fallback."
        $SkipRasa = $true
    }
}

if (-not $SkipRasa) {
    if (-not (Test-Path (Join-Path $AiDir "models"))) {
        Write-Host "No trained Rasa model found. Run this once first:" -ForegroundColor Yellow
        Write-Host 'powershell -ExecutionPolicy Bypass -File .\run-full.ps1 -Setup'
        Write-Host "Starting without Rasa, so backend will use local_fallback."
        $SkipRasa = $true
    }
}

if (-not $SkipRasa) {
    Write-Step "Starting Rasa action server"
    $started += Start-LoggedProcess "rasa-actions" $RasaExe @("run", "actions", "--actions", "actions", "--port", "5055") $AiDir
    Start-Sleep -Seconds 4

    Write-Step "Starting Rasa server"
    $started += Start-LoggedProcess "rasa-server" $RasaExe @("run", "--enable-api", "--cors", "*", "--credentials", "credentials.yml", "--endpoints", "endpoints.yml", "--port", "5005") $AiDir
    Wait-Url "Rasa" "http://127.0.0.1:5005/status" 60 | Out-Null
}

Write-Step "Starting FastAPI backend"
$started += Start-LoggedProcess "backend" "python" @("-m", "uvicorn", "app.main:app", "--reload", "--port", "8000") $BackendDir
Wait-Url "Backend" "http://127.0.0.1:8000/health" 45 | Out-Null

Write-Step "Starting React frontend"
$started += Start-LoggedProcess "frontend" "npm.cmd" @("run", "dev", "--", "--host", "127.0.0.1", "--port", "5173") $FrontendDir
Wait-Url "Frontend" "http://127.0.0.1:5173" 45 | Out-Null

$started | ConvertTo-Json | Set-Content -Path $PidFile -Encoding UTF8

Write-Host ""
Write-Host "All requested services started." -ForegroundColor Green
Write-Host "Frontend: http://127.0.0.1:5173"
Write-Host "Backend:  http://127.0.0.1:8000/health"
if (-not $SkipRasa) {
    Write-Host "Rasa:     http://127.0.0.1:5005/status"
} else {
    Write-Host "Rasa:     skipped, backend will report rasa_connected=false"
}
Write-Host ""
Write-Host "Logs are in: $LogsDir"
Write-Host "Stop everything with:"
Write-Host 'powershell -ExecutionPolicy Bypass -File .\run-full.ps1 -Stop'
