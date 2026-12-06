# start_dashboard.ps1
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "  Cognitive Reasoning Engine - Mission Control Server   " -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan

# Check if port 3080 is currently occupied and kill the occupying process
$connections = Get-NetTCPConnection -LocalPort 3080 -ErrorAction SilentlyContinue
if ($connections) {
    foreach ($conn in $connections) {
        $pidToKill = $conn.OwningProcess
        if ($pidToKill -and $pidToKill -ne 0) {
            Write-Host "[Port Check] Port 3080 is held by PID $pidToKill. Freeing port..." -ForegroundColor Yellow
            Stop-Process -Id $pidToKill -Force -ErrorAction SilentlyContinue
        }
    }
    Start-Sleep -Milliseconds 500
}

Write-Host "Starting server on http://127.0.0.1:3080 ..." -ForegroundColor Green
Write-Host "Open your browser to http://127.0.0.1:3080" -ForegroundColor Yellow
python web/server.py
