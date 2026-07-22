import os
import unittest
import pandas as pd
import tempfile
from src.database.db_manager import DatabaseManager
from src.etl.data_cleaner import DataCleaner
from src.etl.freesis_collector import FreeSISMockCollector
from src.analytics.proxy_engine import LiquidityProxyEngine

class TestPipeline(unittest.TestCase):

    def test_database_upsert(self):
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
            db_path = tmp.name

        try:
            db_mgr = DatabaseManager(db_path=db_path)
            sample_data = pd.DataFrame([
                {
                    "trade_date": "2026-07-20",
                    "category_code": "MMF_CORP",
                    "category_name": "법인 MMF",
                    "is_pure_fund": 1,
                    "balance_amount": 1450000.0,
                    "total_nav": 1453000.0,
                    "flow_amount": 500.0,
                    "dod_change_rate": 0.034
                }
            ])

            # First insert
            count1 = db_mgr.upsert_daily_flows(sample_data)
            self.assertTrue(count1 > 0)

            # Update test (UPSERT)
            sample_data["flow_amount"] = 1200.0
            db_mgr.upsert_daily_flows(sample_data)

            fetched = db_mgr.get_fund_flows(categories=["MMF_CORP"])
            self.assertEqual(len(fetched), 1)
            self.assertEqual(fetched.iloc[0]["flow_amount"], 1200.0)
        finally:
            try:
                if os.path.exists(db_path):
                    os.remove(db_path)
            except Exception:
                pass

    def test_data_cleaner_single_stock_deduction(self):
        collector = FreeSISMockCollector(seed=123)
        mock = collector.generate_mock_data("2026-07-01", "2026-07-05", ["삼성전자채권혼합", "SK하이닉스채권혼합"])

        cleaner = DataCleaner()
        cleaned = cleaner.clean_and_process(mock["fund_type_df"], mock["individual_etf_df"])

        categories = cleaned["category_code"].unique()
        self.assertIn("MIXED_BOND_PURE", categories)
        self.assertIn("SINGLE_STOCK_HYBRID_ETF", categories)

        # Verify that MIXED_BOND_PURE flow + SINGLE_STOCK_HYBRID_ETF flow == MIXED_BOND_GROSS flow
        gross_df = mock["fund_type_df"][mock["fund_type_df"]["category_code"] == "MIXED_BOND_GROSS"]
        pure_df = cleaned[cleaned["category_code"] == "MIXED_BOND_PURE"]
        etf_df = cleaned[cleaned["category_code"] == "SINGLE_STOCK_HYBRID_ETF"]

        d_str = "2026-07-01"
        gross_flow = gross_df[gross_df["trade_date"] == d_str]["flow_amount"].values[0]
        pure_flow = pure_df[pure_df["trade_date"] == d_str]["flow_amount"].values[0]
        etf_flow = etf_df[etf_df["trade_date"] == d_str]["flow_amount"].values[0]

        self.assertAlmostEqual(pure_flow + etf_flow, gross_flow, places=4)

    def test_proxy_engine_signals(self):
        df = pd.DataFrame([
            {"trade_date": "2026-07-20", "category_code": "MMF_CORP", "flow_amount": 6000.0, "balance_amount": 100000.0},
            {"trade_date": "2026-07-20", "category_code": "MMT", "flow_amount": 2000.0, "balance_amount": 80000.0},
            {"trade_date": "2026-07-20", "category_code": "BOND", "flow_amount": 4000.0, "balance_amount": 50000.0},
            {"trade_date": "2026-07-20", "category_code": "MIXED_BOND_PURE", "flow_amount": 100.0, "balance_amount": 20000.0},
            {"trade_date": "2026-07-20", "category_code": "SINGLE_STOCK_HYBRID_ETF", "flow_amount": 900.0, "balance_amount": 5000.0}
        ])

        engine = LiquidityProxyEngine(df)
        res = engine.analyze_latest_signals(window_days=1)

        signal_codes = [s["code"] for s in res["signals"]]
        self.assertIn("MMF_MMT_SURGE", signal_codes)
        self.assertIn("BOND_FLOW_RISE", signal_codes)
        self.assertIn("SINGLE_ETF_ILLUSION_HIGH", signal_codes)

if __name__ == "__main__":
    unittest.main()
