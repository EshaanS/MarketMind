<#
.SYNOPSIS
  Start the full MarketMind dev stack: Postgres (Docker), API (uvicorn --reload), web (next dev).

.DESCRIPTION
  1. Makes sure the Docker engine is running, starting Docker Desktop if needed.
  2. docker compose up -d, then waits until Postgres accepts TCP connections.
  3. Creates api/.env and web/.env.local from their .example files if missing.
  4. Applies migrations (alembic upgrade head).
  5. Opens the API and the web dev server in their own windows and waits until each
     is listening; exits 1 and names the window to check if one doesn't come up.
     A service whose port is already in use is skipped, so re-running is safe.

  Written for Windows PowerShell 5.1 and PowerShell 7.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\dev.ps1
#>
[CmdletBinding()]
param(
    [int]$DockerTimeoutSec = 180,
    [int]$PostgresTimeoutSec = 60,
    [int]$ServerTimeoutSec = 90
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$ApiDir = Join-Path $Root 'api'
$WebDir = Join-Path $Root 'web'
$ApiPort = 8000
$WebPort = 3000

function Write-Step([string]$Message) { Write-Host "==> $Message" -ForegroundColor Cyan }
function Write-Note([string]$Message) { Write-Host "    $Message" -ForegroundColor DarkGray }

# Runs a native command with its output discarded and returns whether it exited 0.
# EAP is relaxed here because Windows PowerShell 5.1 turns native stderr into
# terminating errors when $ErrorActionPreference is 'Stop'.
function Test-Native([scriptblock]$Command) {
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        & $Command *> $null
        return ($LASTEXITCODE -eq 0)
    } catch {
        return $false
    } finally {
        $ErrorActionPreference = $prev
    }
}

function Wait-Until([scriptblock]$Condition, [int]$TimeoutSec, [string]$What) {
    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    while (-not (& $Condition)) {
        if ((Get-Date) -gt $deadline) { throw "Timed out after ${TimeoutSec}s waiting for $What." }
        Start-Sleep -Seconds 2
    }
}

function Get-PortOwner([int]$Port) {
    $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($null -eq $conn) { return $null }
    $proc = Get-Process -Id $conn.OwningProcess -ErrorAction SilentlyContinue
    if ($null -eq $proc) { return "PID $($conn.OwningProcess)" }
    return "$($proc.ProcessName) (PID $($proc.Id))"
}

function Assert-Command([string]$Name, [string]$Hint) {
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "'$Name' was not found on PATH. $Hint"
    }
}

function Copy-EnvIfMissing([string]$Example, [string]$Target) {
    if (-not (Test-Path $Target)) {
        Copy-Item $Example $Target
        Write-Note "Created $(Resolve-Path -Relative $Target) from the example. Fill in any secrets it needs."
    }
}

# Opens a new console window running $Command in $Dir. Uses the same PowerShell
# executable as this script so it works from both powershell.exe and pwsh.exe.
function Start-DevWindow([string]$Title, [string]$Dir, [string]$Command) {
    $shell = (Get-Process -Id $PID).Path
    $inner = "`$Host.UI.RawUI.WindowTitle = '$Title'; Set-Location -LiteralPath '$Dir'; $Command"
    return Start-Process -FilePath $shell -WorkingDirectory $Dir -ArgumentList @('-NoExit', '-Command', $inner) -PassThru
}

# Waits for a process to listen on $Port. Checks the TCP listener table rather than
# making an HTTP request: Windows PowerShell 5.1 resolves 'localhost' to ::1 first and
# times out against servers that only bind 127.0.0.1.
function Wait-ForListener([int]$Port, [System.Diagnostics.Process]$Window, [int]$TimeoutSec) {
    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    while ((Get-Date) -lt $deadline) {
        if (Get-PortOwner $Port) { return $true }
        if ($Window.HasExited) { return $false }
        Start-Sleep -Milliseconds 500
    }
    return $false
}

Push-Location $Root
try {
    Assert-Command 'docker' 'Install Docker Desktop: https://docs.docker.com/desktop/'
    Assert-Command 'uv' 'Install uv: https://docs.astral.sh/uv/'
    Assert-Command 'npm' 'Install Node.js 20+: https://nodejs.org/'

    # --- Docker engine ---------------------------------------------------------
    Write-Step 'Checking Docker engine'
    if (-not (Test-Native { docker info })) {
        $desktop = Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
        if (-not (Test-Path $desktop)) {
            throw "Docker engine is not running and Docker Desktop was not found at '$desktop'. Start it manually."
        }
        Write-Note 'Not running. Starting Docker Desktop...'
        Start-Process -FilePath $desktop
        Wait-Until { Test-Native { docker info } } $DockerTimeoutSec 'the Docker engine'
    }
    Write-Note 'Docker engine is up.'

    # --- Postgres --------------------------------------------------------------
    Write-Step 'Starting Postgres (docker compose up -d)'
    docker compose up -d
    if ($LASTEXITCODE -ne 0) { throw 'docker compose up failed.' }

    # Check over TCP (-h 127.0.0.1), not the Unix socket: during first-time init the
    # postgres image runs a temporary server that only listens on the socket.
    Write-Step 'Waiting for Postgres to accept connections'
    Wait-Until {
        Test-Native { docker compose exec -T db pg_isready -h 127.0.0.1 -U marketmind -d marketmind }
    } $PostgresTimeoutSec 'Postgres'
    Write-Note 'Postgres is ready on localhost:5433.'

    # --- Env files and dependencies ---------------------------------------------
    Copy-EnvIfMissing (Join-Path $ApiDir '.env.example') (Join-Path $ApiDir '.env')
    Copy-EnvIfMissing (Join-Path $WebDir '.env.example') (Join-Path $WebDir '.env.local')

    if (-not (Test-Path (Join-Path $WebDir 'node_modules'))) {
        Write-Step 'Installing web dependencies (npm install)'
        Push-Location $WebDir
        try {
            npm install
            if ($LASTEXITCODE -ne 0) { throw 'npm install failed.' }
        } finally { Pop-Location }
    }

    # --- Migrations ------------------------------------------------------------
    Write-Step 'Applying migrations (alembic upgrade head)'
    Push-Location $ApiDir
    try {
        uv run alembic upgrade head
        if ($LASTEXITCODE -ne 0) { throw 'alembic upgrade failed.' }
    } finally { Pop-Location }

    # --- API and web -----------------------------------------------------------
    Write-Step 'Starting API and web'
    $services = @(
        @{ Name = 'API'; Title = 'MarketMind API'; Dir = $ApiDir; Port = $ApiPort; Url = "http://localhost:$ApiPort/docs"
           Command = "uv run uvicorn app.main:app --reload --port $ApiPort" },
        @{ Name = 'Web'; Title = 'MarketMind web'; Dir = $WebDir; Port = $WebPort; Url = "http://localhost:$WebPort"
           Command = 'npm run dev' }
    )

    $started = @()
    foreach ($svc in $services) {
        $owner = Get-PortOwner $svc.Port
        if ($owner) {
            Write-Note "Port $($svc.Port) is already in use by $owner. Skipping $($svc.Name)."
        } else {
            $svc.Window = Start-DevWindow $svc.Title $svc.Dir $svc.Command
            $started += $svc
        }
    }

    $failed = @()
    foreach ($svc in $started) {
        Write-Note "Waiting for $($svc.Name) on port $($svc.Port)..."
        if (Wait-ForListener $svc.Port $svc.Window $ServerTimeoutSec) {
            Write-Note "$($svc.Name) is up: $($svc.Url)"
        } else {
            $failed += $svc
            Write-Host "    $($svc.Name) did not start listening on port $($svc.Port) within ${ServerTimeoutSec}s." -ForegroundColor Red
            Write-Host "    Check the '$($svc.Title)' window for the error." -ForegroundColor Red
        }
    }

    Write-Host ''
    if ($failed.Count -gt 0) {
        Write-Host 'Dev stack started with errors (see above).' -ForegroundColor Red
        exit 1
    }
    Write-Host 'Dev stack is up. Close the API/web windows (or Ctrl+C in them) to stop them.' -ForegroundColor Green
    Write-Host 'Postgres keeps running; stop it with: docker compose stop' -ForegroundColor Green
} finally {
    Pop-Location
}
