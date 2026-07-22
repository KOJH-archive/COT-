import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional

class LiquidityProxyEngine:
    """
    Business Logic Engine analyzing short-term liquidity proxy signals
    and fund allocation trends across MMF, MMT, Bond, Hybrid funds, and Single-stock ETFs.
    """
    def __init__(self, df: pd.DataFrame):
        self.df = df

    def analyze_latest_signals(self, window_days: int = 5) -> Dict[str, Any]:
        """
        Analyze recent trends over the given window and return structured signals and interpretation text.
        """
        if self.df.empty:
            return {"status": "NO_DATA", "signals": [], "summary_report": "데이터가 존재하지 않습니다."}

        latest_date = self.df['trade_date'].max()
        dates = sorted(self.df['trade_date'].unique())
        recent_dates = dates[-window_days:] if len(dates) >= window_days else dates

        sub_df = self.df[self.df['trade_date'].isin(recent_dates)]

        # Pivot flow_amount by category
        flow_pivot = sub_df.pivot(index='trade_date', columns='category_code', values='flow_amount').fillna(0)
        bal_pivot = sub_df.pivot(index='trade_date', columns='category_code', values='balance_amount').fillna(0)

        # Sum flows over window
        mmf_sum = flow_pivot.get('MMF_CORP', pd.Series(0)).sum()
        mmt_sum = flow_pivot.get('MMT', pd.Series(0)).sum()
        bond_sum = flow_pivot.get('BOND', pd.Series(0)).sum()
        mixed_bond_pure_sum = flow_pivot.get('MIXED_BOND_PURE', pd.Series(0)).sum()
        mixed_equity_sum = flow_pivot.get('MIXED_EQUITY', pd.Series(0)).sum()
        single_etf_sum = flow_pivot.get('SINGLE_STOCK_HYBRID_ETF', pd.Series(0)).sum()

        mmf_mmt_total_flow = mmf_sum + mmt_sum
        bond_total_flow = bond_sum + mixed_bond_pure_sum

        signals = []

        # 1. MMF/MMT Surge or Drop Signal
        if mmf_mmt_total_flow > 5000.0:
            signals.append({
                "code": "MMF_MMT_SURGE",
                "level": "INFO",
                "title": "법인 MMF/MMT 잔고 급증 (단기 부동 자금 풍부)",
                "description": f"최근 {len(recent_dates)}일간 MMF/MMT로 총 {mmf_mmt_total_flow:,.0f}억 원의 법인 대기성 자금이 유입되었습니다. 은행 정기예금 수신 매력도가 하락하거나 자금 집행 대기 상태가 강화된 상태입니다."
            })
        elif mmf_mmt_total_flow < -5000.0:
            signals.append({
                "code": "MMF_MMT_DROP",
                "level": "WARNING",
                "title": "법인 MMF/MMT 잔고 급감 (은행 예금 유치 또는 장기 자산 이동)",
                "description": f"최근 {len(recent_dates)}일간 MMF/MMT에서 총 {abs(mmf_mmt_total_flow):,.0f}억 원의 자금이 유출되었습니다. 분기말/연말 예대율 및 LCR 관리를 위한 은행권 예금 이동이나 장기 채권/펀드 자금 집행이 가능합니다."
            })

        # 2. Risk-on / Duration Extension Signal (Bond & Pure Hybrid Bond rise)
        if bond_total_flow > 3000.0:
            signals.append({
                "code": "BOND_FLOW_RISE",
                "level": "POSITIVE",
                "title": "채권형 및 순수 혼합채권형 펀드 동반 상승 (Duration 이동)",
                "description": f"최근 {len(recent_dates)}일간 채권형/순수혼합채권형으로 총 {bond_total_flow:,.0f}억 원이 유입되었습니다. 금리 인하 기대감 등으로 단기 대기자금이 듀레이션이 긴 채권형 자산으로 자금 이동 중입니다."
            })

        # 3. Single-stock ETF vs Pure Hybrid Fund Illusion Signal
        gross_mixed_bond_sum = mixed_bond_pure_sum + single_etf_sum
        if gross_mixed_bond_sum > 0:
            etf_ratio = (single_etf_sum / gross_mixed_bond_sum) * 100 if gross_mixed_bond_sum else 0
            if etf_ratio > 40.0:
                signals.append({
                    "code": "SINGLE_ETF_ILLUSION_HIGH",
                    "level": "CAUTION",
                    "title": "단일종목 채권혼합 ETF 유입 착시 경고",
                    "description": f"혼합채권형 총 유입액({gross_mixed_bond_sum:,.0f}억 원) 중 {etf_ratio:.1f}%({single_etf_sum:,.0f}억 원)가 퇴직연금 단일종목 ETF(삼성전자/SK하이닉스 등)로 유입되었습니다. 순수 자산배분용 자금 유입은 {mixed_bond_pure_sum:,.0f}억 원입니다."
                })

        # 4. Hybrid Equity Shift (Risk-on)
        if mixed_equity_sum > 1000.0:
            signals.append({
                "code": "MIXED_EQUITY_RISE",
                "level": "POSITIVE",
                "title": "혼합주식형 펀드 자금 유입 (위험자산 선호 회복)",
                "description": f"최근 {len(recent_dates)}일간 혼합주식형 펀드로 {mixed_equity_sum:,.0f}억 원 유입. 시장 위험선호(Risk-on) 심리가 개선되고 있습니다."
            })

        summary_text = f"=== [{latest_date}] 단기 유동성 및 자금 동향 분석 리포트 ===\n"
        summary_text += f"1. 법인 MMF/MMT 유출입: {mmf_mmt_total_flow:+,.0f} 억원\n"
        summary_text += f"2. 순수 채권형/혼합채권형 유출입: {bond_total_flow:+,.0f} 억원\n"
        summary_text += f"3. 단일종목 채권혼합 ETF 유출입: {single_etf_sum:+,.0f} 억원 (순수 혼합채권형: {mixed_bond_pure_sum:+,.0f} 억원)\n"
        summary_text += f"4. 감지된 주요 시그널: {len(signals)}개 항목"

        return {
            "latest_date": latest_date,
            "window_days": window_days,
            "metrics": {
                "mmf_mmt_flow": mmf_mmt_total_flow,
                "bond_total_flow": bond_total_flow,
                "mixed_bond_pure_flow": mixed_bond_pure_sum,
                "single_etf_flow": single_etf_sum,
                "mixed_equity_flow": mixed_equity_sum
            },
            "signals": signals,
            "summary_report": summary_text
        }

    def get_single_stock_breakdown(self, etf_df: Optional[pd.DataFrame] = None) -> Dict[str, Any]:
        """
        Classify and calculate detailed breakdown by target underlying stock:
          - 삼성전자 포함 ETF 잔고/유출입
          - SK하이닉스 포함 ETF 잔고/유출입
          - 기타 단일종목 ETF 잔고/유출입
        """
        if etf_df is None or etf_df.empty:
            return {
                "total_etf_balance": 0.0,
                "samsung_balance": 0.0,
                "hynix_balance": 0.0,
                "other_balance": 0.0,
                "items": []
            }

        latest_date = etf_df['trade_date'].max()
        latest_items = etf_df[etf_df['trade_date'] == latest_date].copy()

        samsung_items = latest_items[latest_items['fund_name'].str.contains('삼성전자', case=False, na=False)]
        hynix_items = latest_items[latest_items['fund_name'].str.contains('SK하이닉스|하이닉스', case=False, na=False)]
        other_items = latest_items[~latest_items['fund_name'].str.contains('삼성전자|SK하이닉스|하이닉스', case=False, na=False)]

        samsung_bal = samsung_items['balance_amount'].sum()
        hynix_bal = hynix_items['balance_amount'].sum()
        other_bal = other_items['balance_amount'].sum()
        total_bal = samsung_bal + hynix_bal + other_bal

        items_summary = []
        for _, row in latest_items.iterrows():
            items_summary.append({
                "fund_name": row['fund_name'],
                "balance_amount": float(row['balance_amount']),
                "flow_amount": float(row.get('flow_amount', 0.0)),
                "weight_pct": round((row['balance_amount'] / total_bal * 100) if total_bal else 0.0, 2)
            })

        return {
            "latest_date": latest_date,
            "total_etf_balance": round(total_bal, 2),
            "samsung_balance": round(samsung_bal, 2),
            "hynix_balance": round(hynix_bal, 2),
            "other_balance": round(other_bal, 2),
            "samsung_pct": round((samsung_bal / total_bal * 100) if total_bal else 0.0, 1),
            "hynix_pct": round((hynix_bal / total_bal * 100) if total_bal else 0.0, 1),
            "other_pct": round((other_bal / total_bal * 100) if total_bal else 0.0, 1),
            "items": sorted(items_summary, key=lambda x: x['balance_amount'], reverse=True)
        }
