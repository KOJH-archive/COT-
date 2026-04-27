let allData = [];
let priceCotChart = null;
let sentimentChart = null;
let volumeOiChart = null;

document.addEventListener('DOMContentLoaded', async () => {
    try {
        const response = await fetch('data/cot_data_v2.json');
        allData = await response.json();
        
        // Initialize date inputs
        if (allData.length > 0) {
            const minDate = allData[0].Report_Date;
            const maxDate = allData[allData.length - 1].Report_Date;
            
            document.getElementById('startDate').value = moment(maxDate).subtract(1, 'year').format('YYYY-MM-DD');
            document.getElementById('endDate').value = maxDate;
            
            updateDashboard();
        }
    } catch (error) {
        console.error('Error loading data:', error);
        document.getElementById('insightBox').innerText = '데이터를 불러오는 중 오류가 발생했습니다.';
    }

    document.getElementById('updateBtn').addEventListener('click', updateDashboard);
});

function updateDashboard() {
    const startDate = document.getElementById('startDate').value;
    const endDate = document.getElementById('endDate').value;

    const filteredData = allData.filter(d => d.Report_Date >= startDate && d.Report_Date <= endDate);

    if (filteredData.length === 0) {
        alert('선택한 기간에 데이터가 없습니다.');
        return;
    }

    renderCharts(filteredData);
    updateStats(filteredData);
    document.getElementById('dateRangeDisplay').innerText = `${startDate} ~ ${endDate}`;
}

function updateStats(data) {
    const last = data[data.length - 1];
    const prev = data.length > 1 ? data[data.length - 2] : last;
    
    // Price Badge
    const priceBadge = document.getElementById('priceBadge');
    priceBadge.querySelector('.value').innerText = `$${last.Close.toFixed(2)}`;
    const priceChange = ((last.Close - prev.Close) / prev.Close * 100).toFixed(2);
    const changeEl = priceBadge.querySelector('.change');
    changeEl.innerText = `${priceChange > 0 ? '+' : ''}${priceChange}%`;
    changeEl.className = `change ${priceChange >= 0 ? 'up' : 'down'}`;

    // Analysis Report - 4 Entities
    document.getElementById('statMM').innerText = last.MM_Net_Pos.toLocaleString();
    document.getElementById('statComm').innerText = last.Comm_Net_Pos.toLocaleString();
    document.getElementById('statSwap').innerText = last.Swap_Net_Pos.toLocaleString();
    document.getElementById('statOther').innerText = last.Other_Net_Pos.toLocaleString();

    // Financial Analysis
    const correlation = last.Corr_Price_MM !== null ? last.Corr_Price_MM.toFixed(4) : "N/A";
    document.getElementById('statCorr').innerText = correlation;

    const positions = data.map(d => d.MM_Net_Pos).filter(v => v !== null);
    if (positions.length > 0) {
        const mean = positions.reduce((a, b) => a + b, 0) / positions.length;
        const stdDev = Math.sqrt(positions.map(x => Math.pow(x - mean, 2)).reduce((a, b) => a + b) / positions.length);
        document.getElementById('statVol').innerText = stdDev.toLocaleString(undefined, {maximumFractionDigits: 0});
    }

    const zscore = last.MM_Net_ZScore;
    let signal = 'Neutral';
    let color = 'white';
    if (zscore !== null) {
        if (zscore > 1.5) { signal = 'Extreme Long (Overbought)'; color = '#f43f5e'; }
        else if (zscore < -1.5) { signal = 'Extreme Short (Oversold)'; color = '#10b981'; }
    }
    
    const signalEl = document.getElementById('statSignal');
    signalEl.innerText = signal;
    signalEl.style.color = color;

    // Insight GPT-style
    const insightBox = document.getElementById('insightBox');
    let insight = zscore !== null ? `현재 Managed Money의 순포지션 Z-Score는 <strong>${zscore.toFixed(2)}</strong>입니다. ` : `현재 세션에 대한 신호 데이터가 부족합니다. `;
    if (zscore !== null && Math.abs(zscore) > 1.5) {
        insight += `과거 데이터 대비 극단적 수준에 도달하여 추세 반전 가능성을 유의해야 합니다. `;
    } else if (zscore !== null) {
        insight += `포지셔닝이 중립 수준에 머물러 있어 펀더멘탈 요인에 의한 가격 흐름이 우세할 것으로 보입니다. `;
    }
    if (correlation !== "N/A") {
        insight += `유가와의 상관계수는 <strong>${correlation}</strong>로 측정되었습니다.`;
    }
    insightBox.innerHTML = insight;
}

function renderCharts(data) {
    const labels = data.map(d => d.Report_Date);
    const prices = data.map(d => d.Close);
    const vols = data.map(d => d.Volume / 1000); // K-units
    const ois = data.map(d => d.Open_Interest_All / 1000);
    
    const mmPos = data.map(d => d.MM_Net_Pos);
    const commPos = data.map(d => d.Comm_Net_Pos);
    const swapPos = data.map(d => d.Swap_Net_Pos);
    const otherPos = data.map(d => d.Other_Net_Pos);

    // Chart 1: Price vs All 4 Entities
    if (priceCotChart) priceCotChart.destroy();
    const ctx1 = document.getElementById('priceCotChart').getContext('2d');
    priceCotChart = new Chart(ctx1, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                { label: 'WTI Price ($)', data: prices, borderColor: '#f59e0b', yAxisID: 'yPrice', borderWidth: 2, pointRadius: 0, tension: 0.3 },
                { label: 'MM (Spec)', data: mmPos, borderColor: '#3b82f6', yAxisID: 'yPos', borderWidth: 2, pointRadius: 0, tension: 0.3 },
                { label: 'Comm (Producer)', data: commPos, borderColor: '#f43f5e', yAxisID: 'yPos', borderWidth: 1.5, pointRadius: 0, tension: 0.1, borderDash: [5, 5] },
                { label: 'Swap Dealer', data: swapPos, borderColor: '#10b981', yAxisID: 'yPos', borderWidth: 1, pointRadius: 0, tension: 0.1 },
                { label: 'Other', data: otherPos, borderColor: '#a855f7', yAxisID: 'yPos', borderWidth: 1, pointRadius: 0, tension: 0.1 }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            scales: {
                yPrice: { type: 'linear', position: 'left', grid: { color: 'rgba(255,255,255,0.05)' }, title: { display: true, text: 'Price ($)', color: '#94a3b8' } },
                yPos: { type: 'linear', position: 'right', grid: { display: false }, title: { display: true, text: 'Net Position', color: '#94a3b8' } }
            },
            plugins: { legend: { labels: { color: 'white', boxWidth: 12 } } }
        }
    });

    // Chart 2: Sentiment (Index & Z-Score)
    const zscores = data.map(d => d.MM_Net_ZScore);
    const index = data.map(d => d.MM_Net_Index);
    if (sentimentChart) sentimentChart.destroy();
    const ctx2 = document.getElementById('sentimentChart').getContext('2d');
    sentimentChart = new Chart(ctx2, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [
                { label: 'COT Index', data: index, backgroundColor: index.map(v => v > 80 ? '#f43f5e' : (v < 20 ? '#10b981' : 'rgba(255,255,255,0.1)')), yAxisID: 'yIndex' },
                { label: 'Z-Score', data: zscores, type: 'line', borderColor: 'white', borderWidth: 1, yAxisID: 'yZ', pointRadius: 0 }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                yIndex: { min: 0, max: 100, position: 'left', grid: { color: 'rgba(255,255,255,0.05)' } },
                yZ: { min: -3, max: 3, position: 'right', grid: { display: false } }
            },
            plugins: { legend: { labels: { color: 'white' } } }
        }
    });

    // Chart 3: Volume & OI
    if (volumeOiChart) volumeOiChart.destroy();
    const ctx3 = document.getElementById('volumeOiChart').getContext('2d');
    volumeOiChart = new Chart(ctx3, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                { label: 'Open Interest (K)', data: ois, backgroundColor: 'rgba(59, 130, 246, 0.1)', borderColor: '#3b82f6', fill: true, borderWidth: 1, pointRadius: 0 },
                { label: 'Weekly Volume (K)', data: vols, type: 'bar', backgroundColor: 'rgba(245, 158, 11, 0.3)', borderWidth: 0 }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            scales: {
                y: { grid: { color: 'rgba(255,255,255,0.05)' }, title: { display: true, text: 'Quantity (K contracts)', color: '#94a3b8' } }
            },
            plugins: { legend: { labels: { color: 'white' } } }
        }
    });
}
