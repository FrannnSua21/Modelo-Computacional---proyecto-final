$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$frontend = Join-Path $root "frontend"
$python = Join-Path $root ".venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    $python = (Get-Command python -ErrorAction Stop).Source
}

if (-not (Test-Path (Join-Path $root "data\simulations\demo_fields.npz"))) {
    Push-Location $root
    try {
        & $python scripts\generate_synthetic.py
        if ($LASTEXITCODE -ne 0) {
            throw "No se pudieron generar los datos sintéticos."
        }
    } finally {
        Pop-Location
    }
}

if (-not (Test-Path (Join-Path $frontend "node_modules"))) {
    throw "Faltan dependencias del frontend. Ejecuta primero: cd frontend; npm install"
}

$npm = (Get-Command npm.cmd -ErrorAction Stop).Source

try {
    $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health" -TimeoutSec 2
    if ($health.status -ne "ok") {
        throw "La API existente no responde correctamente."
    }
    Write-Host "API ya activa en http://127.0.0.1:8000"
} catch {
    Start-Process -FilePath $python `
        -ArgumentList @("-m", "uvicorn", "backend.main:app", "--reload", "--host", "127.0.0.1", "--port", "8000") `
        -WorkingDirectory $root
}

$viewerUrl = "http://localhost:5173"
$response = $null
try {
    $response = Invoke-WebRequest -UseBasicParsing -Uri $viewerUrl -TimeoutSec 2
} catch {
    $frontendCommand = "`"$npm`" run dev"
    Start-Process -FilePath $env:ComSpec `
        -ArgumentList @("/k", $frontendCommand) `
        -WorkingDirectory $frontend
}

if (-not $response) {
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri $viewerUrl -TimeoutSec 2
            if ($response.StatusCode -eq 200) {
                break
            }
        } catch {
            Start-Sleep -Seconds 1
        }
    }
}

if (-not $response -or $response.StatusCode -ne 200) {
    throw "Vite no inició en el puerto 5173. Revisa la ventana del frontend."
}

Start-Process $viewerUrl
Write-Host "Visor: $viewerUrl"
Write-Host "API:   http://127.0.0.1:8000"
