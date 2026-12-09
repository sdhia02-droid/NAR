# S11 - Start everything the NAR demo needs, then run the smoke test.
#   1. Docker stack (Hadoop, Spark, MongoDB, Redis), waits until MongoDB and Redis answer
#   2. API (FastAPI on :8000) and dashboard (Vite on :5173), each in its own minimised window
#   3. smoke test; opens the dashboard in the browser if it passes
# Run from the project folder:  powershell -ExecutionPolicy Bypass -File scripts\start.ps1
# Data must already be loaded (see README, "Rebuild the data"). Stop with scripts\stop.ps1.

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
if (-not (Test-Path ".env")) { throw ".env is missing: copy .env.example to .env and fill it in (README, step 1)" }

function Wait-Until([string]$what, [scriptblock]$test, [int]$seconds = 90) {
    $deadline = (Get-Date).AddSeconds($seconds)
    while ((Get-Date) -lt $deadline) {
        try { if (& $test) { Write-Host "  $what ready"; return } } catch { }
        Start-Sleep -Seconds 2
    }
    throw "$what not ready after $seconds s"
}

function Test-Http([string]$url) {
    try { return (Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 3).StatusCode -eq 200 } catch { return $false }
}

Write-Host "1/3 Docker stack"
docker compose up -d
if ($LASTEXITCODE -ne 0) { throw "docker compose failed: is Docker Desktop running?" }
Wait-Until "MongoDB" { (docker exec nar-mongo mongosh --quiet --eval "db.runCommand({ping:1}).ok") -eq "1" }
Wait-Until "Redis" { (docker exec nar-redis redis-cli ping) -eq "PONG" }
# Hadoop daemons do not come back with the containers: start HDFS + YARN if the NameNode is not running (never formats)
if (-not ((docker exec nar-hadoop-master jps) -match "NameNode")) {
    docker exec nar-hadoop-master bash -c "./start-hadoop.sh > /tmp/start-hadoop.log 2>&1"
}
Wait-Until "HDFS (out of safe mode)" { (docker exec nar-hadoop-master hdfs dfsadmin -safemode get 2>$null) -match "OFF" } 120

Write-Host "2/3 API and dashboard"
if (-not (Test-Path "dashboard\node_modules")) { npm --prefix dashboard install }
if (-not (Test-Http "http://127.0.0.1:8000/health")) {
    Start-Process python -ArgumentList "-X", "utf8", "-m", "uvicorn", "main:app", "--app-dir", "api", "--host", "127.0.0.1", "--port", "8000" `
        -WindowStyle Minimized
}
if (-not (Test-Http "http://127.0.0.1:5173")) {
    Start-Process npm.cmd -ArgumentList "--prefix", "dashboard", "run", "dev" -WindowStyle Minimized
}
Wait-Until "API" { Test-Http "http://127.0.0.1:8000/health" }
Wait-Until "Dashboard" { Test-Http "http://127.0.0.1:5173" }

Write-Host "3/3 Smoke test"
python -X utf8 scripts\smoke_test.py
if ($LASTEXITCODE -ne 0) { throw "smoke test failed: see the FAIL lines above" }
Start-Process "http://127.0.0.1:5173"
Write-Host "`nNAR is up: dashboard http://127.0.0.1:5173  |  API http://127.0.0.1:8000/docs"
