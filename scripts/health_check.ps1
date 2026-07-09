Param(
  [string]$AppUrl = "http://localhost:8000"
)

function Invoke-Check($Path) {
  try {
    $full = "$AppUrl$Path"
    $resp = Invoke-WebRequest -Uri $full -Method GET -UseBasicParsing -TimeoutSec 5
    if ($resp.StatusCode -ge 200 -and $resp.StatusCode -lt 400) {
      Write-Host "[OK] $Path"
    } else {
      Write-Host "[FAIL] $Path ($($resp.StatusCode))" -ForegroundColor Red
      return $false
    }
  }
  catch {
    Write-Host "[FAIL] $Path ($($_.Exception.Message))" -ForegroundColor Red
    return $false
  }
  return $true
}

$all = $true
$all = (Invoke-Check '/') -and $all
$all = (Invoke-Check '/admin/login/') -and $all

if ($all) { Write-Host 'All health checks passed'; exit 0 } else { Write-Host 'Some checks failed' -ForegroundColor Yellow; exit 1 }
