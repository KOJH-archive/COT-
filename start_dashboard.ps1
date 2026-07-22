Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "[단기 유동성 및 자금 동향 모니터링 - 웹 대시보드]" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "웹 대시보드 서버를 시작합니다 (http://localhost:5000)..."

Start-Process "http://localhost:5000"
py src/dashboard/app.py
