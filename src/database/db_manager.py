import os
import sqlite3
import pandas as pd
from typing import Optional, List, Dict, Any

DEFAULT_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "liquidity_monitoring.db")
SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema.sql")

class DatabaseManager:
    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self.init_db()

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        """Initialize SQLite database using schema.sql DDL."""
        if os.path.exists(SCHEMA_PATH):
            with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
                schema_sql = f.read()
            with self.get_connection() as conn:
                conn.executescript(schema_sql)
                conn.commit()

    def upsert_daily_flows(self, df: pd.DataFrame) -> int:
        """
        UPSERT daily fund flow records dataframe into daily_fund_flows table.
        If (trade_date, category_code) exists, update values. Otherwise, insert.
        """
        if df.empty:
            return 0

        required_cols = ['trade_date', 'category_code', 'category_name', 'balance_amount', 'total_nav', 'flow_amount', 'dod_change_rate']
        for col in required_cols:
            if col not in df.columns:
                df[col] = 0 if col in ['balance_amount', 'total_nav', 'flow_amount', 'dod_change_rate'] else ''

        upsert_sql = """
        INSERT INTO daily_fund_flows (
            trade_date, category_code, category_name, is_pure_fund,
            balance_amount, total_nav, flow_amount, dod_change_rate, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(trade_date, category_code) DO UPDATE SET
            category_name = excluded.category_name,
            is_pure_fund = excluded.is_pure_fund,
            balance_amount = excluded.balance_amount,
            total_nav = excluded.total_nav,
            flow_amount = excluded.flow_amount,
            dod_change_rate = excluded.dod_change_rate,
            updated_at = CURRENT_TIMESTAMP;
        """

        records = []
        for _, row in df.iterrows():
            is_pure = int(row.get('is_pure_fund', 1 if row['category_code'] != 'SINGLE_STOCK_HYBRID_ETF' else 0))
            records.append((
                str(row['trade_date']),
                str(row['category_code']),
                str(row['category_name']),
                is_pure,
                float(row['balance_amount']),
                float(row['total_nav']),
                float(row['flow_amount']),
                float(row['dod_change_rate'])
            ))

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.executemany(upsert_sql, records)
            conn.commit()
            return cursor.rowcount

    def get_fund_flows(self, start_date: Optional[str] = None, end_date: Optional[str] = None, categories: Optional[List[str]] = None) -> pd.DataFrame:
        """Fetch deduplicated, date-sorted fund flow records as pandas DataFrame."""
        query = """
        SELECT 
            trade_date, 
            category_code, 
            category_name, 
            is_pure_fund,
            MAX(balance_amount) as balance_amount, 
            MAX(total_nav) as total_nav, 
            MAX(flow_amount) as flow_amount, 
            MAX(dod_change_rate) as dod_change_rate
        FROM daily_fund_flows 
        WHERE 1=1
        """
        params = []

        if start_date:
            query += " AND trade_date >= ?"
            params.append(start_date)
        if end_date:
            query += " AND trade_date <= ?"
            params.append(end_date)
        if categories:
            placeholders = ",".join(["?"] * len(categories))
            query += f" AND category_code IN ({placeholders})"
            params.extend(categories)

        query += " GROUP BY trade_date, category_code ORDER BY trade_date ASC, category_code ASC"

        with self.get_connection() as conn:
            return pd.read_sql_query(query, conn, params=params)

    def get_latest_date(self) -> Optional[str]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT MAX(trade_date) FROM daily_fund_flows")
            row = cursor.fetchone()
            return row[0] if row and row[0] else None
