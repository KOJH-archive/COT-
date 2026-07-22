Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "[단기 유동성 및 자금 동향 모니터링 - ETL 파이프라인]" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "FreeSIS 데이터 수집, 단일종목 ETF 차감 정제, DB 적재 및 Tableau CSV 출력을 진행합니다..."

py run_pipeline.py

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "파이프라인 실행이 완료되었습니다." -ForegroundColor Green
