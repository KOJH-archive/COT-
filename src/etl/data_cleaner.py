import os
import json
import logging
import pandas as pd
from typing import Dict, List, Tuple

logger = logging.getLogger(__name__)

EXCLUSION_CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "config", "exclusion_rules.json")

class DataCleaner:
    def __init__(self, config_path: str = EXCLUSION_CONFIG_PATH):
        self.config_path = config_path
        self.excluded_keywords, self.category_names = self._load_config()

    def _load_config(self) -> Tuple[List[str], Dict[str, str]]:
        if os.path.exists(self.config_path):
            with open(self.config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("excluded_keywords", []), data.get("target_categories", {})
        return ["삼성전자채권혼합", "SK하이닉스채권혼합", "Nvidia채권혼합"], {}

    def clean_and_process(self, fund_type_df: pd.DataFrame, individual_etf_df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean, normalize units (to 억원), and execute single-stock ETF deduction logic.
        Outputs final DataFrame with categories:
          - BOND (채권형)
          - MIXED_BOND_PURE (순수 혼합채권형 = 전체 혼합채권형 - 단일종목 ETF)
          - MIXED_EQUITY (혼합주식형)
          - MMF_CORP (법인 MMF)
          - MMT (특정금전신탁)
          - SINGLE_STOCK_HYBRID_ETF (단일종목 채권혼합 ETF - 별도 관리)
        """
        if fund_type_df.empty:
            return pd.DataFrame()

        # 1. Identify single-stock hybrid ETFs by keywords
        pattern = "|".join(self.excluded_keywords)
        is_target_etf = individual_etf_df['fund_name'].str.contains(pattern, case=False, na=False)
        target_etfs_df = individual_etf_df[is_target_etf].copy()

        # 2. Daily aggregate of target single-stock ETFs
        etf_daily_agg = target_etfs_df.groupby('trade_date').agg(
            single_stock_flow=('flow_amount', 'sum'),
            single_stock_balance=('balance_amount', 'sum'),
            single_stock_nav=('total_nav', 'sum')
        ).reset_index()

        # 3. Process fund_type_df
        clean_records = []
        trade_dates = fund_type_df['trade_date'].unique()

        for d_str in trade_dates:
            day_type_data = fund_type_df[fund_type_df['trade_date'] == d_str]
            etf_day_data = etf_daily_agg[etf_daily_agg['trade_date'] == d_str]

            single_flow = etf_day_data['single_stock_flow'].values[0] if not etf_day_data.empty else 0.0
            single_bal = etf_day_data['single_stock_balance'].values[0] if not etf_day_data.empty else 0.0
            single_nav = etf_day_data['single_stock_nav'].values[0] if not etf_day_data.empty else 0.0

            # Add SINGLE_STOCK_HYBRID_ETF category
            clean_records.append({
                "trade_date": d_str,
                "category_code": "SINGLE_STOCK_HYBRID_ETF",
                "category_name": self.category_names.get("SINGLE_STOCK_HYBRID_ETF", "단일종목 채권혼합 ETF"),
                "is_pure_fund": 0,
                "balance_amount": round(single_bal, 2),
                "total_nav": round(single_nav, 2),
                "flow_amount": round(single_flow, 2),
                "dod_change_rate": round((single_flow / single_bal * 100) if single_bal else 0.0, 4)
            })

            for _, row in day_type_data.iterrows():
                cat = row['category_code']
                bal = float(row['balance_amount'])
                nav = float(row['total_nav'])
                flow = float(row['flow_amount'])

                if cat == "MIXED_BOND_GROSS":
                    # Deduct single-stock ETF from gross hybrid bond
                    pure_bal = max(0.0, bal - single_bal)
                    pure_nav = max(0.0, nav - single_nav)
                    pure_flow = flow - single_flow

                    clean_records.append({
                        "trade_date": d_str,
                        "category_code": "MIXED_BOND_PURE",
                        "category_name": self.category_names.get("MIXED_BOND_PURE", "순수 혼합채권형"),
                        "is_pure_fund": 1,
                        "balance_amount": round(pure_bal, 2),
                        "total_nav": round(pure_nav, 2),
                        "flow_amount": round(pure_flow, 2),
                        "dod_change_rate": round((pure_flow / pure_bal * 100) if pure_bal else 0.0, 4)
                    })
                elif cat in ["BOND", "MIXED_EQUITY", "MMF_CORP", "MMT"]:
                    cat_name = self.category_names.get(cat, cat)
                    clean_records.append({
                        "trade_date": d_str,
                        "category_code": cat,
                        "category_name": cat_name,
                        "is_pure_fund": 1,
                        "balance_amount": round(bal, 2),
                        "total_nav": round(nav, 2),
                        "flow_amount": round(flow, 2),
                        "dod_change_rate": round((flow / bal * 100) if bal else 0.0, 4)
                    })

        result_df = pd.DataFrame(clean_records)
        return result_df.sort_values(by=['trade_date', 'category_code']).reset_index(drop=True)
