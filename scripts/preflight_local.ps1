param(
    [switch]$SkipDocker
)

$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host "`n== $Message ==" -ForegroundColor Cyan
}

function Test-HttpOk {
    param(
        [string]$Name,
        [string]$Url
    )

    $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 20
    if ($response.StatusCode -lt 200 -or $response.StatusCode -ge 400) {
        throw "$Name returned HTTP $($response.StatusCode)"
    }
    Write-Host "$Name OK ($($response.StatusCode))"
}

function Invoke-Checked {
    param(
        [scriptblock]$Command,
        [string]$FailureMessage
    )

    & $Command
    if ($LASTEXITCODE -ne 0) {
        throw $FailureMessage
    }
}

Write-Step "Git guardrails"
$trackedTestenv = git ls-files testenv
if ($trackedTestenv) {
    throw "testenv is still tracked by Git. Run: git rm -r --cached --ignore-unmatch testenv"
}

$localComposeStatus = git status --short --untracked-files=all docker-compose.local.yml docker-compose.vavir.local.yml
if ($localComposeStatus) {
    throw "Local compose files are visible to Git: $localComposeStatus"
}

git status --short --untracked-files=all | Select-Object -First 80

if (-not $SkipDocker) {
    Write-Step "Start local containers"
    Invoke-Checked { docker compose -f docker-compose.local.yml up -d --build --wait } "Central containers did not become healthy"
    Invoke-Checked { docker compose -f docker-compose.vavir.local.yml up -d --build --wait } "VAVIR containers did not become healthy"

    Write-Step "Container status"
    docker compose -f docker-compose.local.yml ps
    docker compose -f docker-compose.vavir.local.yml ps

    Write-Step "HTTP checks"
    Test-HttpOk -Name "Central home" -Url "http://localhost:8000/"
    Test-HttpOk -Name "FastAPI docs" -Url "http://localhost:9000/docs"

    Write-Step "Internal VAVIR checks"
    Invoke-Checked { docker compose -f docker-compose.vavir.local.yml exec auth-service curl -f http://localhost:9002/health } "Auth Service healthcheck failed"
    Invoke-Checked { docker compose -f docker-compose.vavir.local.yml exec vavir curl -f http://localhost:9001/health } "VAVIR healthcheck failed"
}

Write-Step "Preflight complete"
Write-Host "Local validation is ready for browser review before remote transfer."