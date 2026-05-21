<#
Start-Moodle.ps1
Automates Docker Desktop start and runs docker compose for the local Moodle stack.
Run as Administrator in PowerShell.
#>

function Write-ErrAndExit($msg) {
    Write-Host "ERROR: $msg" -ForegroundColor Red
    exit 1
}

Write-Host "== Start Moodle helper =="

# Ensure script runs from any location
$repo = 'D:\coding\solver'
$composeFile = Join-Path $repo 'docker-compose.yml'

Write-Host "Checking for 'docker'..."
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Host "docker CLI not found." -ForegroundColor Yellow
    Write-Host "Attempting to start Docker Desktop (if installed)..."
    $dockerExe = 'C:\Program Files\Docker\Docker\Docker Desktop.exe'
    if (Test-Path $dockerExe) {
        Start-Process -FilePath $dockerExe -WindowStyle Minimized
        Write-Host "Started Docker Desktop; waiting for daemon..."
    } else {
        Write-Host "Docker Desktop not found in default location." -ForegroundColor Yellow
        Write-Host "If you want the script to install Docker Desktop, run PowerShell as admin and install via winget:"
        Write-Host "  winget install -e --id Docker.DockerDesktop"
        Write-ErrAndExit "docker not available. Install Docker Desktop and re-run this script."
    }
}

# Wait for docker daemon to be ready
$maxWait = 120
$waited = 0
while ($true) {
    try {
        docker info > $null 2>&1
        if ($LASTEXITCODE -eq 0) { break }
    } catch { }
    Start-Sleep -Seconds 2
    $waited += 2
    if ($waited -ge $maxWait) { Write-ErrAndExit "Timed out waiting for Docker daemon." }
}

Write-Host "Docker daemon is ready."

if (-not (Test-Path $composeFile)) { Write-ErrAndExit "Compose file not found at $composeFile" }

Write-Host "Bringing up compose stack..."
Push-Location $repo
try {
    docker compose up -d
    Write-Host "docker compose up -d finished. Listing services..."
    docker compose ps
} catch {
    Write-ErrAndExit "docker compose failed: $_"
}

Write-Host "Showing last 200 lines of logs for moodle and db..."
docker compose logs --tail=200 moodle
docker compose logs --tail=200 db

Write-Host "Port 8080 usage (netstat):"
netstat -ano | findstr :8080

Pop-Location

Write-Host "Done. Open http://localhost:8080 in your browser and log in with the admin credentials from docker-compose.yml"
