import os
import sys
import json
import logging

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

from flask import Flask, jsonify, render_template_string, request, send_from_directory
from src.database.db_manager import DatabaseManager
from src.analytics.proxy_engine import LiquidityProxyEngine

logger = logging.getLogger(__name__)

app = Flask(__name__)
db_manager = DatabaseManager()

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>단기 유동성 및 자금 동향 개별 모니터링 시스템</title>
    <!-- Google Fonts -->
    <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@300;400;500;700&family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
    <!-- Chart.js -->
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        :root {
            --bg-color: #f8fafc;
            --card-bg: #ffffff;
            --border-color: #cbd5e1;
            --text-dark: #0f172a;
            --text-muted: #64748b;

            --color-mmf: #ec4899;       /* Magenta */
            --color-mmt: #f43f5e;       /* Rose */
            --color-bond: #2563eb;      /* Blue */
            --color-mixed-pure: #9333ea;/* Purple */
            --color-etf: #e11d48;       /* Red */
            --color-equity: #d97706;    /* Amber */
        }

        * { box-sizing: border-box; margin: 0; padding: 0; }

        body {
            font-family: 'Noto Sans KR', 'Inter', sans-serif;
            background-color: var(--bg-color);
            color: var(--text-dark);
            padding: 20px;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.04);
            padding: 24px;
        }

        .header-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding-bottom: 16px;
            border-bottom: 2px solid #0f172a;
            margin-bottom: 20px;
        }

        .header-title h1 {
            font-size: 22px;
            font-weight: 700;
            color: #0f172a;
        }

        .header-title p {
            font-size: 13px;
            color: var(--text-muted);
            margin-top: 4px;
        }

        /* Top Category Navigation Tabs */
        .category-nav {
            display: flex;
            gap: 10px;
            border-bottom: 2px solid #e2e8f0;
            margin-bottom: 20px;
            padding-bottom: 2px;
        }

        .cat-tab {
            background: transparent;
            border: none;
            padding: 10px 18px;
            font-size: 14px;
            font-weight: 600;
            color: var(--text-muted);
            cursor: pointer;
            border-bottom: 3px solid transparent;
            transition: all 0.2s ease;
            display: flex;
            align-items: center;
            gap: 6px;
        }

        .cat-tab:hover { color: var(--text-dark); }

        .cat-tab.active {
            color: #2563eb;
            border-bottom-color: #2563eb;
        }

        /* Controls Sub-Bar */
        .sub-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: #f1f5f9;
            padding: 10px 16px;
            border-radius: 8px;
            margin-bottom: 20px;
        }

        .btn-group { display: flex; gap: 6px; }

        .sub-btn {
            background: #ffffff;
            border: 1px solid #cbd5e1;
            color: #334155;
            padding: 6px 14px;
            font-size: 13px;
            border-radius: 6px;
            cursor: pointer;
            font-weight: 500;
        }

        .sub-btn.active {
            background: #0f172a;
            color: #ffffff;
            border-color: #0f172a;
            font-weight: 600;
        }

        /* Summary Stats Cards on Active Tab */
        .tab-summary-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
            gap: 16px;
            margin-bottom: 20px;
        }

        .stat-card {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: 16px;
        }

        .stat-title { font-size: 12px; color: var(--text-muted); font-weight: 500; margin-bottom: 4px; }
        .stat-value { font-size: 22px; font-weight: 700; color: #0f172a; }
        .stat-sub { font-size: 12px; margin-top: 4px; }
        .pos { color: #16a34a; font-weight: 600; }
        .neg { color: #dc2626; font-weight: 600; }

        /* Chart Section */
        .chart-box {
            position: relative;
            height: 480px;
            width: 100%;
            border: 1px solid #e2e8f0;
            background: #ffffff;
            border-radius: 8px;
            padding: 16px;
            margin-bottom: 20px;
        }

        .chart-header-text {
            font-size: 16px;
            font-weight: 700;
            margin-bottom: 12px;
            color: #0f172a;
        }

        .download-btn {
            background: #ffffff;
            border: 1px solid #94a3b8;
            color: #334155;
            padding: 6px 18px;
            border-radius: 6px;
            font-size: 13px;
            font-weight: 600;
            cursor: pointer;
            text-decoration: none;
            display: inline-block;
        }

        .download-btn:hover { background: #f8fafc; }
    </style>
</head>
<body>

<div class="container">
    <div class="header-bar">
        <div class="header-title">
            <h1>단기 유동성 및 자금 동향 개별 모니터링 시스템</h1>
            <p>Financial Investment Association (FreeSIS) Categorized Daily Flow & ETF Deduction Engine</p>
        </div>
        <div style="display: flex; gap: 8px;">
            <button class="sub-btn" onclick="triggerETL()">🔄 데이터 최신화 (ETL)</button>
            <a href="/api/export/csv" class="download-btn">📥 Tableau CSV 내보내기</a>
        </div>
    </div>

    <!-- Top Main Category Navigation Tabs (Separate Views!) -->
    <div class="category-nav">
        <button class="cat-tab active" onclick="setCategory('MMF_MMT')" id="tabMMF">🏦 법인 MMF & MMT (단기 부동자금)</button>
        <button class="cat-tab" onclick="setCategory('BOND')" id="tabBond">📈 채권형 펀드 (듀레이션 이동)</button>
        <button class="cat-tab" onclick="setCategory('HYBRID')" id="tabHybrid">⚖️ 순수 혼합채권형 vs 단일종목 ETF (착시 차감)</button>
        <button class="cat-tab" onclick="setCategory('EQUITY')" id="tabEquity">🚀 혼합주식형 펀드 (위험선호)</button>
        <button class="cat-tab" onclick="setCategory('TOTAL')" id="tabTotal">🌐 전체 통합 비교 차트</button>
    </div>

    <!-- Sub Controls Bar -->
    <div class="sub-bar">
        <!-- Display Metric Toggle -->
        <div class="btn-group">
            <button class="sub-btn active" onclick="setMetric('BALANCE')" id="mBal">누적 잔고 (억원)</button>
            <button class="sub-btn" onclick="setMetric('FLOW')" id="mFlow">일별 순유출입 (DoD 억원)</button>
            <button class="sub-btn" onclick="setMetric('BASE100')" id="m100">100 기준 지수화 (%)</button>
        </div>

        <!-- Date Range Filter -->
        <div class="btn-group">
            <button class="sub-btn" onclick="setRange(180)" id="r180">6개월</button>
            <button class="sub-btn" onclick="setRange(365)" id="r365">1년</button>
            <button class="sub-btn active" onclick="setRange(730)" id="r730">전체 (2024~2026)</button>
        </div>
    </div>

    <!-- Single-Stock Detailed Breakdown Panel -->
    <div id="etfBreakdownPanel" style="display: none; margin-bottom: 24px;">
        <div style="background: #fff1f2; border: 1px solid #fecdd3; border-radius: 8px; padding: 16px; margin-bottom: 16px;">
            <div style="font-size: 16px; font-weight: 700; color: #9f1239; margin-bottom: 8px;">🎯 삼성전자 & SK하이닉스 단일종목 ETF 개별 분류 현황</div>
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px;" id="etfStockCards">
                <!-- Renders dynamically -->
            </div>
        </div>

        <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 16px;">
            <div style="font-size: 14px; font-weight: 700; color: #0f172a; margin-bottom: 12px;">📋 개별 ETF 종목별 수량 및 잔고 세부 파악 (차감 대상 전체)</div>
            <table style="width: 100%; border-collapse: collapse; font-size: 13px;">
                <thead>
                    <tr style="background: #f8fafc; border-bottom: 2px solid #cbd5e1;">
                        <th style="padding: 10px; text-align: left;">ETF 종목명</th>
                        <th style="padding: 10px; text-align: right;">최신 잔고 (억원)</th>
                        <th style="padding: 10px; text-align: right;">최신 잔고 (조원)</th>
                        <th style="padding: 10px; text-align: right;">일별 순유출입 (억원)</th>
                        <th style="padding: 10px; text-align: right;">단일종목 ETF 중 비중 (%)</th>
                    </tr>
                </thead>
                <tbody id="etfTableBody">
                    <!-- Renders dynamically -->
                </tbody>
            </table>
        </div>
    </div>

    <!-- Active Category Summary Stat Cards -->
    <div class="tab-summary-grid" id="statCards">
        <!-- Renders dynamically per active tab -->
    </div>

    <!-- Single Category Focused Chart Canvas -->
    <div class="chart-box">
        <div class="chart-header-text" id="chartHeaderTitle">🏦 법인 MMF & MMT 단기 유동성 추이</div>
        <canvas id="categoryChart"></canvas>
    </div>

    <!-- Download Action Bar -->
    <div style="text-align: center; margin-top: 12px;">
        <a href="/api/export/csv" class="download-btn">다운로드 (CSV 데이터)</a>
    </div>
</div>

<script>
    let chartInstance = null;
    let currentCategory = 'MMF_MMT';
    let currentMetric = 'BALANCE';
    let currentDays = 730;
    let rawData = [];

    async function initDashboard() {
        await loadData();
    }

    async function loadData() {
        try {
            const res = await fetch('/api/data/flows');
            rawData = await res.json();
            renderDashboard();
        } catch (err) {
            console.error(err);
        }
    }

    function setCategory(cat) {
        currentCategory = cat;
        document.querySelectorAll('.cat-tab').forEach(b => b.classList.remove('active'));
        if (cat === 'MMF_MMT') document.getElementById('tabMMF').classList.add('active');
        if (cat === 'BOND') document.getElementById('tabBond').classList.add('active');
        if (cat === 'HYBRID') document.getElementById('tabHybrid').classList.add('active');
        if (cat === 'EQUITY') document.getElementById('tabEquity').classList.add('active');
        if (cat === 'TOTAL') document.getElementById('tabTotal').classList.add('active');
        renderDashboard();
    }

    function setMetric(metric) {
        currentMetric = metric;
        document.querySelectorAll('#mBal, #mFlow, #m100').forEach(b => b.classList.remove('active'));
        if (metric === 'BALANCE') document.getElementById('mBal').classList.add('active');
        if (metric === 'FLOW') document.getElementById('mFlow').classList.add('active');
        if (metric === 'BASE100') document.getElementById('m100').classList.add('active');
        renderDashboard();
    }

    function setRange(days) {
        currentDays = days;
        document.querySelectorAll('#r180, #r365, #r730').forEach(b => b.classList.remove('active'));
        document.getElementById(`r${days}`).classList.add('active');
        renderDashboard();
    }

    function renderDashboard() {
        if (!rawData || rawData.length === 0) return;
        renderStatCards();
        renderETFBreakdown();
        renderChart();
    }

    async function renderETFBreakdown() {
        const panel = document.getElementById('etfBreakdownPanel');
        if (currentCategory !== 'HYBRID') {
            panel.style.display = 'none';
            return;
        }

        panel.style.display = 'block';

        try {
            const res = await fetch('/api/analytics/etf_breakdown');
            const data = await res.json();

            const cardsEl = document.getElementById('etfStockCards');
            cardsEl.innerHTML = `
                <div style="background: #ffffff; padding: 10px 14px; border-radius: 6px; border: 1px solid #fecdd3;">
                    <div style="font-size: 11px; color: #9f1239;">🔵 삼성전자 포함 ETF 잔고</div>
                    <div style="font-size: 18px; font-weight: 700; color: #881337;">${(data.samsung_balance / 10000).toFixed(2)} 조원</div>
                    <div style="font-size: 11px; color: #be123c;">비중: ${data.samsung_pct}%</div>
                </div>
                <div style="background: #ffffff; padding: 10px 14px; border-radius: 6px; border: 1px solid #fecdd3;">
                    <div style="font-size: 11px; color: #9f1239;">🟢 SK하이닉스 포함 ETF 잔고</div>
                    <div style="font-size: 18px; font-weight: 700; color: #881337;">${(data.hynix_balance / 10000).toFixed(2)} 조원</div>
                    <div style="font-size: 11px; color: #be123c;">비중: ${data.hynix_pct}%</div>
                </div>
                <div style="background: #ffffff; padding: 10px 14px; border-radius: 6px; border: 1px solid #fecdd3;">
                    <div style="font-size: 11px; color: #9f1239;">🟣 기타 단일종목 ETF 잔고</div>
                    <div style="font-size: 18px; font-weight: 700; color: #881337;">${(data.other_balance / 10000).toFixed(2)} 조원</div>
                    <div style="font-size: 11px; color: #be123c;">비중: ${data.other_pct}%</div>
                </div>
            `;

            const tbody = document.getElementById('etfTableBody');
            tbody.innerHTML = '';

            data.items.forEach(item => {
                const tr = document.createElement('tr');
                tr.style.borderBottom = '1px solid #f1f5f9';
                tr.innerHTML = `
                    <td style="padding: 10px; font-weight: 600; color: #0f172a;">${item.fund_name}</td>
                    <td style="padding: 10px; text-align: right; color: #334155;">${Number(item.balance_amount).toLocaleString()} 억원</td>
                    <td style="padding: 10px; text-align: right; font-weight: 700; color: #0f172a;">${(item.balance_amount / 10000).toFixed(2)} 조원</td>
                    <td style="padding: 10px; text-align: right; color: ${item.flow_amount >= 0 ? '#16a34a' : '#dc2626'};">${item.flow_amount >= 0 ? '+' : ''}${Number(item.flow_amount).toLocaleString()} 억원</td>
                    <td style="padding: 10px; text-align: right; font-weight: 600; color: #2563eb;">${item.weight_pct}%</td>
                `;
                tbody.appendChild(tr);
            });
        } catch (err) {
            console.error(err);
        }
    }

    function getFilteredData() {
        const allDates = [...new Set(rawData.map(d => d.trade_date))].sort();
        const dates = allDates.slice(-currentDays);
        return { dates, records: rawData.filter(d => dates.includes(d.trade_date)) };
    }

    function renderStatCards() {
        const { dates, records } = getFilteredData();
        const latestDate = dates[dates.length - 1];
        const latestRecords = records.filter(r => r.trade_date === latestDate);

        const statCardsEl = document.getElementById('statCards');
        statCardsEl.innerHTML = '';

        const getVal = (code) => latestRecords.find(r => r.category_code === code) || { balance_amount: 0, flow_amount: 0 };

        let cardDefs = [];

        if (currentCategory === 'MMF_MMT') {
            const mmf = getVal('MMF_CORP');
            const mmt = getVal('MMT');
            cardDefs = [
                { title: '🏦 법인 MMF 최근 잔고', bal: mmf.balance_amount, flow: mmf.flow_amount },
                { title: '🏢 특정금전신탁(MMT) 최근 잔고', bal: mmt.balance_amount, flow: mmt.flow_amount },
                { title: '💧 단기 부동자금 합계 (MMF+MMT)', bal: mmf.balance_amount + mmt.balance_amount, flow: mmf.flow_amount + mmt.flow_amount }
            ];
        } else if (currentCategory === 'BOND') {
            const bond = getVal('BOND');
            cardDefs = [
                { title: '📈 채권형 펀드 최근 잔고', bal: bond.balance_amount, flow: bond.flow_amount }
            ];
        } else if (currentCategory === 'HYBRID') {
            const pure = getVal('MIXED_BOND_PURE');
            const etf = getVal('SINGLE_STOCK_HYBRID_ETF');
            const grossBal = pure.balance_amount + etf.balance_amount;
            const grossFlow = pure.flow_amount + etf.flow_amount;
            const etfShare = grossFlow > 0 ? ((etf.flow_amount / grossFlow) * 100).toFixed(1) : 0;

            cardDefs = [
                { title: '📊 혼합채권형 전체 잔고 (FreeSIS 수집)', bal: grossBal, flow: grossFlow, sub: '단일종목 ETF 포함 전체' },
                { title: '🎯 단일종목 채권혼합 ETF 잔고 (차감 대상)', bal: etf.balance_amount, flow: etf.flow_amount, sub: '삼성전자/SK하이닉스/Nvidia 등' },
                { title: '⚖️ 순수 혼합채권형 잔고 (차감 후 실질 잔고)', bal: pure.balance_amount, flow: pure.flow_amount, sub: '자산배분용 실질 펀드 잔고' },
                { title: '⚠️ 단일종목 ETF 유입 비중', custom: `${etfShare}%`, sub: `공식: (34.5조 전체 - 3.8조 ETF) = ${ (pure.balance_amount/10000).toFixed(2) }조 원` }
            ];
        } else if (currentCategory === 'EQUITY') {
            const eq = getVal('MIXED_EQUITY');
            cardDefs = [
                { title: '🚀 혼합주식형 펀드 최근 잔고', bal: eq.balance_amount, flow: eq.flow_amount }
            ];
        } else {
            const mmf = getVal('MMF_CORP');
            const bond = getVal('BOND');
            const pure = getVal('MIXED_BOND_PURE');
            cardDefs = [
                { title: '🏦 법인 MMF', bal: mmf.balance_amount, flow: mmf.flow_amount },
                { title: '📈 채권형', bal: bond.balance_amount, flow: bond.flow_amount },
                { title: '⚖️ 순수 혼합채권형', bal: pure.balance_amount, flow: pure.flow_amount }
            ];
        }

        cardDefs.forEach(c => {
            const el = document.createElement('div');
            el.className = 'stat-card';
            if (c.custom) {
                el.innerHTML = `
                    <div class="stat-title">${c.title}</div>
                    <div class="stat-value" style="color:#e11d48;">${c.custom}</div>
                    <div class="stat-sub" style="color:#64748b;">${c.sub}</div>
                `;
            } else {
                const sign = c.flow >= 0 ? '+' : '';
                const cls = c.flow >= 0 ? 'pos' : 'neg';
                el.innerHTML = `
                    <div class="stat-title">${c.title}</div>
                    <div class="stat-value">${(c.bal / 10000).toFixed(2)} 조원</div>
                    <div class="stat-sub">일별 DoD: <span class="${cls}">${sign}${Number(c.flow).toLocaleString()} 억원</span></div>
                `;
            }
            statCardsEl.appendChild(el);
        });
    }

    function renderChart() {
        const { dates, records } = getFilteredData();
        const ctx = document.getElementById('categoryChart').getContext('2d');
        if (chartInstance) chartInstance.destroy();

        const titleEl = document.getElementById('chartHeaderTitle');
        let datasets = [];

        const extractField = (catCode) => dates.map(d => {
            const item = records.find(x => x.trade_date === d && x.category_code === catCode);
            if (!item) return 0;
            return currentMetric === 'FLOW' ? item.flow_amount : item.balance_amount;
        });

        const norm = (arr) => {
            const base = arr.find(v => v !== 0) || 1;
            return arr.map(v => (v / base) * 100);
        };

        if (currentCategory === 'MMF_MMT') {
            titleEl.innerText = "🏦 [단독 뷰] 법인 MMF 및 특정금전신탁(MMT) 단기 부동자금 추이";
            let mmfData = extractField('MMF_CORP');
            let mmtData = extractField('MMT');

            if (currentMetric === 'BASE100') { mmfData = norm(mmfData); mmtData = norm(mmtData); }

            datasets = [
                {
                    type: currentMetric === 'FLOW' ? 'bar' : 'line',
                    label: '법인 MMF',
                    data: mmfData,
                    borderColor: '#ec4899',
                    backgroundColor: currentMetric === 'FLOW' ? 'rgba(236, 72, 153, 0.5)' : 'rgba(236, 72, 153, 0.08)',
                    borderWidth: 2.5, fill: currentMetric !== 'FLOW', pointRadius: 0, tension: 0.4, spanGaps: true
                },
                {
                    type: currentMetric === 'FLOW' ? 'bar' : 'line',
                    label: '특정금전신탁 (MMT)',
                    data: mmtData,
                    borderColor: '#f43f5e',
                    backgroundColor: currentMetric === 'FLOW' ? 'rgba(244, 63, 94, 0.5)' : 'rgba(244, 63, 94, 0.08)',
                    borderWidth: 2.5, fill: currentMetric !== 'FLOW', pointRadius: 0, tension: 0.4, spanGaps: true
                }
            ];

        } else if (currentCategory === 'BOND') {
            titleEl.innerText = "📈 [단독 뷰] 채권형 펀드 일별 설정액 및 잔고 추이";
            let bondData = extractField('BOND');
            if (currentMetric === 'BASE100') bondData = norm(bondData);

            datasets = [
                {
                    type: currentMetric === 'FLOW' ? 'bar' : 'line',
                    label: '채권형 펀드',
                    data: bondData,
                    borderColor: '#2563eb',
                    backgroundColor: currentMetric === 'FLOW' ? 'rgba(37, 99, 235, 0.5)' : 'rgba(37, 99, 235, 0.08)',
                    borderWidth: 3, fill: currentMetric !== 'FLOW', pointRadius: 0, tension: 0.4, spanGaps: true
                }
            ];

        } else if (currentCategory === 'HYBRID') {
            titleEl.innerText = "⚖️ [단독 뷰] 순수 혼합채권형 vs 단일종목 ETF(삼성전자/SK하이닉스) 착시 차감 전용 비교";
            let pureData = extractField('MIXED_BOND_PURE');
            let etfData = extractField('SINGLE_STOCK_HYBRID_ETF');

            if (currentMetric === 'BASE100') { pureData = norm(pureData); etfData = norm(etfData); }

            datasets = [
                {
                    type: currentMetric === 'FLOW' ? 'bar' : 'line',
                    label: '순수 혼합채권형 (단일종목 차감)',
                    data: pureData,
                    borderColor: '#9333ea',
                    backgroundColor: currentMetric === 'FLOW' ? 'rgba(147, 51, 234, 0.5)' : 'rgba(147, 51, 234, 0.1)',
                    borderWidth: 3, fill: currentMetric !== 'FLOW', pointRadius: 0, tension: 0.4, spanGaps: true,
                    yAxisID: currentMetric === 'BALANCE' ? 'yPure' : 'y'
                },
                {
                    type: currentMetric === 'FLOW' ? 'bar' : 'line',
                    label: '단일종목 채권혼합 ETF (삼성/SK)',
                    data: etfData,
                    borderColor: '#e11d48',
                    backgroundColor: currentMetric === 'FLOW' ? 'rgba(225, 29, 72, 0.5)' : 'rgba(225, 29, 72, 0.1)',
                    borderWidth: 3, fill: currentMetric !== 'FLOW', pointRadius: 0, tension: 0.4, spanGaps: true,
                    yAxisID: currentMetric === 'BALANCE' ? 'yETF' : 'y'
                }
            ];

        } else if (currentCategory === 'EQUITY') {
            titleEl.innerText = "🚀 [단독 뷰] 혼합주식형 펀드 잔고 및 자금 유출입 추이";
            let eqData = extractField('MIXED_EQUITY');
            if (currentMetric === 'BASE100') eqData = norm(eqData);

            datasets = [
                {
                    type: currentMetric === 'FLOW' ? 'bar' : 'line',
                    label: '혼합주식형 펀드',
                    data: eqData,
                    borderColor: '#d97706',
                    backgroundColor: currentMetric === 'FLOW' ? 'rgba(217, 119, 6, 0.5)' : 'rgba(217, 119, 6, 0.08)',
                    borderWidth: 3, fill: currentMetric !== 'FLOW', pointRadius: 0, tension: 0.4, spanGaps: true
                }
            ];

        } else {
            titleEl.innerText = "🌐 [전체 통합 뷰] 주요 유동성 지표 통합 비교";
            let mmfD = extractField('MMF_CORP');
            let bondD = extractField('BOND');
            let pureD = extractField('MIXED_BOND_PURE');
            let etfD = extractField('SINGLE_STOCK_HYBRID_ETF');

            if (currentMetric === 'BASE100') { mmfD = norm(mmfD); bondD = norm(bondD); pureD = norm(pureD); etfD = norm(etfD); }

            datasets = [
                { label: '법인 MMF', data: mmfD, borderColor: '#ec4899', borderWidth: 2, pointRadius: 0, tension: 0.4, spanGaps: true },
                { label: '채권형', data: bondD, borderColor: '#2563eb', borderWidth: 2, pointRadius: 0, tension: 0.4, spanGaps: true },
                { label: '순수 혼합채권형', data: pureD, borderColor: '#9333ea', borderWidth: 2, pointRadius: 0, tension: 0.4, spanGaps: true },
                { label: '단일종목 ETF', data: etfD, borderColor: '#e11d48', borderWidth: 2, pointRadius: 0, tension: 0.4, spanGaps: true }
            ];
        }

        let scalesConf = {
            x: { grid: { color: '#f1f5f9' }, ticks: { color: '#64748b', maxTicksLimit: 10 } },
            y: {
                type: 'linear', display: true, beginAtZero: false,
                grid: { color: '#f1f5f9' }, ticks: { color: '#334155' },
                title: { display: true, text: currentMetric === 'FLOW' ? '일별 순유출입 (억원)' : (currentMetric === 'BASE100' ? '지수 (Base 100)' : '누적 잔고 (억원)') }
            }
        };

        if (currentCategory === 'HYBRID' && currentMetric === 'BALANCE') {
            scalesConf.yPure = { type: 'linear', display: true, position: 'left', beginAtZero: false, title: { display: true, text: '순수 혼합채권형 (억원)', color: '#9333ea' }, ticks: { color: '#9333ea' } };
            scalesConf.yETF = { type: 'linear', display: true, position: 'right', beginAtZero: false, title: { display: true, text: '단일종목 ETF (억원)', color: '#e11d48' }, ticks: { color: '#e11d48' }, grid: { drawOnChartArea: false } };
            delete scalesConf.y;
        }

        chartInstance = new Chart(ctx, {
            data: { labels: dates, datasets: datasets },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: { mode: 'index', intersect: false },
                plugins: { legend: { display: true, position: 'bottom' } },
                scales: scalesConf
            }
        });
    }

    async function triggerETL() {
        try {
            await fetch('/api/etl/run', { method: 'POST' });
            await loadData();
            alert('ETL 데이터 최신화 완료');
        } catch (err) {
            alert('ETL 실패');
        }
    }

    window.onload = initDashboard;
</script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route("/api/data/flows")
def get_flows():
    df = db_manager.get_fund_flows()
    return jsonify(df.to_dict(orient="records"))

@app.route("/api/analytics/signals")
def get_signals():
    df = db_manager.get_fund_flows()
    engine = LiquidityProxyEngine(df)
    return jsonify(engine.analyze_latest_signals())

@app.route("/api/analytics/etf_breakdown")
def get_etf_breakdown():
    from src.etl.freesis_collector import FreeSISMockCollector
    from src.etl.data_cleaner import DataCleaner
    cleaner = DataCleaner()
    collector = FreeSISMockCollector(seed=42)
    mock_data = collector.generate_mock_data("2026-07-01", "2026-07-22", cleaner.excluded_keywords)
    engine = LiquidityProxyEngine(mock_data["fund_type_df"])
    return jsonify(engine.get_single_stock_breakdown(mock_data["individual_etf_df"]))

@app.route("/api/etl/run", methods=["POST"])
def run_etl():
    from run_pipeline import execute_pipeline
    execute_pipeline(days_back=730)
    return jsonify({"status": "SUCCESS"})

@app.route("/api/export/csv")
def export_csv():
    from src.dashboard.tableau_export import TableauExporter
    exporter = TableauExporter(db_manager)
    filepath = exporter.export_to_csv()
    filename = os.path.basename(filepath)
    return send_from_directory(os.path.dirname(filepath), filename, as_attachment=True)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
