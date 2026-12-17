# ============================================================
#  MedFed - Start All Services
#  Run this script from: c:\Users\poorn\OneDrive\Desktop\medfed\
# ============================================================

$ROOT = $PSScriptRoot

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "   MedFed - Privacy-Preserving Federated Healthcare AI" -ForegroundColor Cyan
Write-Host "   Secure Healthcare AI Without Sharing Patient Data" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# ── Step 1: Check MongoDB ──────────────────────────────────
Write-Host "[ 1/3 ] Checking MongoDB..." -ForegroundColor Yellow
$mongo = Get-Service MongoDB -ErrorAction SilentlyContinue
if ($mongo -and $mongo.Status -eq 'Running') {
    Write-Host "        MongoDB is running." -ForegroundColor Green
} else {
    Write-Host "        Starting MongoDB service..." -ForegroundColor Yellow
    Start-Service MongoDB -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 3
    $mongo = Get-Service MongoDB -ErrorAction SilentlyContinue
    if ($mongo -and $mongo.Status -eq 'Running') {
        Write-Host "        MongoDB started." -ForegroundColor Green
    } else {
        Write-Host "        WARNING: MongoDB may not be running." -ForegroundColor Red
        Write-Host "        Install from: https://www.mongodb.com/try/download/community" -ForegroundColor Red
    }
}

# ── Step 2: Start Backend ─────────────────────────────────
Write-Host ""
Write-Host "[ 2/3 ] Starting Backend (FastAPI on port 8002)..." -ForegroundColor Yellow

# Kill anything already on 8002
$existing = netstat -ano 2>$null | Select-String ":8002 " | Select-String "LISTENING"
if ($existing) {
    $pid8002 = ($existing -split '\s+')[-1]
    if ($pid8002 -match '^\d+$') {
        taskkill /PID $pid8002 /F 2>&1 | Out-Null
        Start-Sleep -Seconds 2
    }
}

Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$ROOT\backend'; Write-Host 'MedFed Backend' -ForegroundColor Cyan; .\venv\Scripts\python.exe -m uvicorn app.main:app --reload --reload-dir app --host 127.0.0.1 --port 8002 --log-level info"
) -WindowStyle Normal

Write-Host "        Backend starting in new window..." -ForegroundColor Green
Start-Sleep -Seconds 15

# ── Step 3: Start Frontend ────────────────────────────────
Write-Host ""
Write-Host "[ 3/3 ] Starting Frontend (Vite on port 5173)..." -ForegroundColor Yellow

# Kill anything already on 5173 (stale Vite processes cause proxy issues)
$existing2 = netstat -ano 2>$null | Select-String ":5173 " | Select-String "LISTENING"
if ($existing2) {
    $pid5173 = ($existing2 -split '\s+')[-1]
    if ($pid5173 -match '^\d+$') {
        taskkill /PID $pid5173 /F 2>&1 | Out-Null
        Start-Sleep -Seconds 2
        Write-Host "        Cleared stale frontend process." -ForegroundColor DarkGray
    }
}

Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$ROOT\frontend'; Write-Host 'MedFed Frontend' -ForegroundColor Cyan; npm run dev"
) -WindowStyle Normal

Write-Host "        Frontend starting in new window..." -ForegroundColor Green
Start-Sleep -Seconds 8

# ── Done ─────────────────────────────────────────────────
Write-Host ""
Write-Host "============================================================" -ForegroundColor Green
Write-Host "   MedFed is starting up!" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Green
Write-Host ""
Write-Host "   Web App  ->  http://localhost:5173" -ForegroundColor Cyan
Write-Host "   API Docs ->  http://localhost:8002/docs" -ForegroundColor Cyan
Write-Host "   API Root ->  http://localhost:8002" -ForegroundColor Cyan
Write-Host ""
Write-Host "   Demo Accounts:" -ForegroundColor Yellow
Write-Host "   Admin      ->  admin@medfed.ai      / MedFed@Admin2024" -ForegroundColor White
Write-Host "   Researcher ->  researcher@medfed.ai / MedFed@Research2024" -ForegroundColor White
Write-Host "   Hospital   ->  hospital@medfed.ai   / MedFed@Hospital2024" -ForegroundColor White
Write-Host ""
Write-Host "   NOTE: Wait ~10 seconds for both servers to fully start." -ForegroundColor DarkYellow
Write-Host "   For Educational and Research Purposes Only." -ForegroundColor DarkGray
Write-Host "============================================================" -ForegroundColor Green
Write-Host ""

# Open browser after short delay
Start-Sleep -Seconds 5
Start-Process "http://localhost:5173"
