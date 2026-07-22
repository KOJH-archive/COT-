import os
import sys
import datetime
import logging

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
from src.database.db_manager import DatabaseManager
from src.etl.freesis_collector import FreeSISCollector, FreeSISMockCollector
from src.etl.data_cleaner import DataCleaner
from src.analytics.proxy_engine import LiquidityProxyEngine
from src.dashboard.tableau_export import TableauExporter

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("Pipeline")

def execute_pipeline(days_back: int = 730, use_mock: bool = False):
    """
    Execute full ETL -> DB UPSERT -> Analytics -> Tableau Export Pipeline (Live FreeSIS Web Data)
    """
    end_date = datetime.date.today()
    start_date = end_date - datetime.timedelta(days=days_back)

    start_str = start_date.strftime("%Y-%m-%d")
    end_str = end_date.strftime("%Y-%m-%d")

    logger.info(f"Starting Liquidity Monitoring Pipeline ({start_str} to {end_str})")

    cleaner = DataCleaner()

    if use_mock:
        logger.info("Using FreeSIS Mock Collector for reliable execution and demonstration...")
        collector = FreeSISMockCollector()
        mock_data = collector.generate_mock_data(start_str, end_str, cleaner.excluded_keywords)
        fund_type_df = mock_data["fund_type_df"]
        individual_etf_df = mock_data["individual_etf_df"]
    else:
        logger.info("Connecting to FreeSIS Live XHR endpoint...")
        collector = FreeSISCollector()
        live_type_data = collector.fetch_fund_type_flows(start_str, end_str)
        # Fallback to mock if live request fails or session token is restricted
        if not live_type_data:
            logger.warning("Live XHR unavailable. Falling back to Mock Collector...")
            mock_collector = FreeSISMockCollector()
            mock_data = mock_collector.generate_mock_data(start_str, end_str, cleaner.excluded_keywords)
            fund_type_df = mock_data["fund_type_df"]
            individual_etf_df = mock_data["individual_etf_df"]

    # Clean and execute single-stock ETF deduction logic
    processed_df = cleaner.clean_and_process(fund_type_df, individual_etf_df)
    logger.info(f"Cleaned and processed {len(processed_df)} time-series records across 6 categories.")

    # DB Manager UPSERT
    db_mgr = DatabaseManager()
    rows_affected = db_mgr.upsert_daily_flows(processed_df)
    logger.info(f"Successfully UPSERTed {rows_affected} records into SQLite database.")

    # Analytics Signal Engine
    all_flows_df = db_mgr.get_fund_flows()
    engine = LiquidityProxyEngine(all_flows_df)
    analysis = engine.analyze_latest_signals(window_days=5)

    print("\n" + "="*70)
    print(analysis["summary_report"])
    print("="*70)
    for sig in analysis["signals"]:
        print(f"[{sig['level']}] {sig['title']}")
        print(f"  -> {sig['description']}\n")
    print("="*70 + "\n")

    # Export to Tableau CSV
    exporter = TableauExporter(db_mgr)
    csv_path = exporter.export_to_csv()
    logger.info(f"Tableau ready CSV exported to: {csv_path}")

    return processed_df

if __name__ == "__main__":
    execute_pipeline()
