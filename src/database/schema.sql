-- Short-term Liquidity and Fund Flow Monitoring DB Schema

CREATE TABLE IF NOT EXISTS daily_fund_flows (
    trade_date TEXT NOT NULL,          -- 일자 (YYYY-MM-DD)
    category_code TEXT NOT NULL,       -- BOND, MIXED_BOND_PURE, MIXED_EQUITY, MMF_CORP, MMT, SINGLE_STOCK_HYBRID_ETF
    category_name TEXT NOT NULL,       -- 채권형, 순수 혼합채권형, 혼합주식형, 법인 MMF, 특정금전신탁(MMT), 단일종목 채권혼합 ETF
    is_pure_fund INTEGER DEFAULT 1,    -- 1: 단일종목 차감 순수 펀드, 0: 단일종목 ETF / 합계
    balance_amount REAL DEFAULT 0,     -- 잔고 (억원)
    total_nav REAL DEFAULT 0,          -- 순자산액 (억원)
    flow_amount REAL DEFAULT 0,        -- 전일대비 순유출입 (억원)
    dod_change_rate REAL DEFAULT 0,    -- 전일대비 증감률 (%)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (trade_date, category_code)
);

CREATE INDEX IF NOT EXISTS idx_trade_date ON daily_fund_flows (trade_date);
CREATE INDEX IF NOT EXISTS idx_category_code ON daily_fund_flows (category_code);
