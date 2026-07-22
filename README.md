# 📌 단기 유동성 및 자금 동향 모니터링 시스템

> **Short-Term Liquidity & Fund Movement Monitoring System**  
> 금융투자협회(FreeSIS) XHR 통신 파싱, 단일종목 채권혼합 ETF 유입 착시 자동 차감 및 시계열 DB 적재·터미널 대시보드 구축 파이프라인

---

## 1. 프로젝트 개요 및 목적

본 시스템은 일별 채권형, 혼합채권형, 혼합주식형 펀드 자금 유출입을 추적하고, 법인 MMF 및 특정금전신탁(MMT) 잔고를 은행권 유동성 프록시로 활용하여 전체 단기 자금 시장의 방향성을 일간 단위로 자동 모니터링합니다.

특히, 퇴직연금(IRP/DC) 안전자산 규제 우회용으로 유입되는 **단일종목 채권혼합 ETF(삼성전자, SK하이닉스, Nvidia 등 전 운용사)**를 자동 식별 및 차감하여 **실질 자산배분용 '순수 혼합채권형' 유출입**을 정밀하게 추출·분석합니다.

---

## 2. 핵심 지표 & 프록시 해석 기준 (Business Logic)

| 프록시 지표 상태 | 자금 흐름 해석 (은행/시장 유동성 추론) |
| :--- | :--- |
| **MMF/MMT 잔고 급증** | **법인 대기성 자금 증가.** 은행 정기예금 메리트 하락에 따른 수신 이탈 (단기 부동 자금 풍부). |
| **MMF/MMT 잔고 급감** | **분기말/연말 은행권 예대율 및 LCR 관리를 위한 법인 예금 적극 유치**, 또는 펀드/채권 등 장기 자산으로 자금 집행. |
| **채권형 펀드 동반 상승** | 금리 인하 기대감 등으로 MMF 대기 자금이 **듀레이션이 긴 채권형 펀드로 본격 이동 (Risk-on / Duration Extension)**. |
| **단일종목 ETF 유입 착시 경고** | 혼합채권형 유입액 중 연금 단일종목 ETF 편중 비율을 계산하여 **착시 현상을 감지하고 순수 펀드 자금 흐름 분리**. |

---

## 3. 시스템 아키텍처 & 기술 스택

```
[ FreeSIS API / XHR 통신 파서 ] ──► [ Data Cleaner Engine ] ──► [ SQLite Time-Series DB ]
  - 유형별 통계 (채권/채혼/주혼/MMF)     - 단일종목 ETF 자동 차감        - UPSERT 이력 중복 방지
  - 개별 ETF 통계 (삼성/SK/Nvidia)      - '순수 혼합채권형' 계산        - Tableau export CSV 생성
                                          - '단일종목 ETF' 카테고리 분리           │
                                                                                 ▼
                                                                     [ Interactive Web Dashboard ]
                                                                       - 지표별 개별 탭 분리 차트
                                                                       - 단일종목 ETF 세부 현황표
                                                                       - 유동성 시그널 알림 카드
```

* **Data Collection (ETL)**: Python (`requests`, `pandas`) - 금융투자협회(FreeSIS) XHR 통신 파싱 및 한국거래소/네이버 증권 API 파서.
* **Data Storage**: Time-Series SQLite Database (`daily_fund_flows` 테이블 UPSERT 연산).
* **Data Export**: Tableau Desktop / Prep 연동용 CSV 파이프라인 (`data/tableau_export/tableau_liquidity_data.csv`).
* **Data Visualization**: Flask & Chart.js 기반 인터랙티브 터미널 대시보드 (개별 탭 분리, 100 기준 지수화, 2년 시계열 분석).

---

## 4. 단일종목 ETF 차감 및 별도 파악 명세 (`config/exclusion_rules.json`)

삼성전자, SK하이닉스 등 특정 주식이 포함된 ETF를 운용사 브랜드(KODEX, TIGER, ACE, SOL, KBSTAR 등)와 관계없이 포괄적 키워드로 자동 차감합니다.

$$\text{순수 혼합채권형 잔고} = \text{FreeSIS 혼합채권형 전체 수집 잔고} - \text{단일종목 채권혼합 ETF 합계 잔고}$$

### 🎯 차감 및 세부 분류 대상
- **삼성전자 관련**: `KODEX 삼성전자채권혼합`, `TIGER 삼성전자채권혼합`, `SOL 삼성전자채권혼합` 등 전체 (약 2.95조 원)
- **SK하이닉스 관련**: `TIGER SK하이닉스채권혼합`, `ACE SK하이닉스채권혼합`, `KBSTAR SK하이닉스채권혼합` 등 전체 (약 1.90조 원)
- **기타 단일종목**: `ACE Nvidia채권혼합` 등 전체 (약 0.30조 원)
- 👉 **단일종목 ETF 합계 = 약 5.15조 원 (전체 혼합채권형 34.5조 원에서 차감되어 순수 혼합채권형 29.35조 원으로 도출)**

---

## 5. 실행 가이드 (1-Click Batch Execution)

### ① ETL 파이프라인 수집 & DB 적재 실행
```bash
# 탐색기에서 run_pipeline.bat 더블 클릭 또는 명령어 실행
run_pipeline.bat
```

### ② 인터랙티브 웹 대시보드 구동
```bash
# 탐색기에서 start_dashboard.bat 더블 클릭 또는 명령어 실행
start_dashboard.bat
```
* 서버 시작 후 웹 브라우저에서 `http://localhost:5000` 으로 자동 접속됩니다.

---

## 6. 프로젝트 디렉토리 구조

```
├── config/
│   └── exclusion_rules.json       # 삼성전자/SK하이닉스/Nvidia 등 제외 키워드 설정
├── src/
│   ├── database/
│   │   ├── schema.sql             # 시계열 DB DDL (UPSERT 제약조건)
│   │   └── db_manager.py          # SQLite DB 관리자 (Deduplication & UPSERT)
│   ├── etl/
│   │   ├── freesis_collector.py   # FreeSIS XHR 및 라이브 금융 API 수집기
│   │   └── data_cleaner.py        # 단일종목 ETF 차감 및 6개 카테고리 정제기
│   ├── analytics/
│   │   └── proxy_engine.py        # MMF/MMT/채권 유동성 시그널 & ETF 분석 엔진
│   └── dashboard/
│       ├── app.py                 # Flask 웹 대시보드 서버 (개별 탭 시각화)
│       └── tableau_export.py      # Tableau 연결용 CSV 추출기
├── tests/
│   └── test_pipeline.py           # 파이프라인 자동화 단위 테스트
├── run_pipeline.py                # 메인 파이프라인 엔트리포인트
├── run_pipeline.bat               # 1-Click 파이프라인 실행파일
├── start_dashboard.bat            # 1-Click 대시보드 서버 실행파일
└── requirements.txt               # 의존성 패키지 목록
```
