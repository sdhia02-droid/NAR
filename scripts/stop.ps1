# S11 - Stop the NAR demo: API and dashboard processes, then the Docker stack (data volumes are kept).
# Run from the project folder:  powershell -ExecutionPolicy Bypass -File scripts\stop.ps1

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
foreach ($port in 8000, 5173) {
    Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue |
        ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }
}
docker compose stop
Write-Host "NAR stopped (containers kept; data intact). Start again with scripts\start.ps1"
