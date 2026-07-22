import os
import sys
import pandas as pd
import logging

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.database.db_manager import DatabaseManager

logger = logging.getLogger(__name__)

class TableauExporter:
    def __init__(self, db_manager: DatabaseManager, output_dir: str = "data/tableau_export"):
        self.db = db_manager
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    def export_to_csv(self, filename: str = "tableau_liquidity_data.csv") -> str:
        """Export full time-series dataset to CSV for Tableau connection."""
        df = self.db.get_fund_flows()
        filepath = os.path.join(self.output_dir, filename)
        df.to_csv(filepath, index=False, encoding="utf-8-sig")
        logger.info(f"Exported {len(df)} records to {filepath}")
        return filepath

    def export_dual_axis_view(self, filename: str = "tableau_dual_axis_view.csv") -> str:
        """
        Create a flattened dual-axis view for Tableau:
        - Primary Axis: Cumulative Balance (잔고)
        - Secondary Axis: Daily Net Flow (DoD 순유출입)
        """
        df = self.db.get_fund_flows()
        if df.empty:
            return ""

        # Pivot to create easy dual-axis fields for Tableau
        pivot_balance = df.pivot(index='trade_date', columns='category_code', values='balance_amount').add_suffix('_balance')
        pivot_flow = df.pivot(index='trade_date', columns='category_code', values='flow_amount').add_suffix('_flow')

        merged = pd.concat([pivot_balance, pivot_flow], axis=1).reset_index()
        filepath = os.path.join(self.output_dir, filename)
        merged.to_csv(filepath, index=False, encoding="utf-8-sig")
        return filepath
