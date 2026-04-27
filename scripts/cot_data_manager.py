import pandas as pd
import requests
import zipfile
import io
import os
import yfinance as yf
from datetime import datetime, timedelta
import json
import numpy as np

# Configuration
COT_ZIP_URLS = [
    "https://www.cftc.gov/files/dea/history/fut_disagg_txt_2026.zip",
    "https://www.cftc.gov/files/dea/history/fut_disagg_txt_2025.zip",
    "https://www.cftc.gov/files/dea/history/fut_disagg_txt_2024.zip",
]
WTI_MARKET_NAMES = [
    "CRUDE OIL, LIGHT SWEET - NEW YORK MERCANTILE EXCHANGE",
    "WTI FINANCIAL CRUDE OIL - NEW YORK MERCANTILE EXCHANGE",
    "CRUDE OIL, LIGHT SWEET-WTI - ICE FUTURES EUROPE" # Option to include ICE WTI if desired
]
WTI_SYMBOL = "CL=F"
OUTPUT_PATH = "data/cot_data_v2.json"

def download_cot_data():
    all_data = []
    print("Downloading COT data...")
    for url in COT_ZIP_URLS:
        try:
            response = requests.get(url)
            if response.status_code == 200:
                with zipfile.ZipFile(io.BytesIO(response.content)) as z:
                    for filename in z.namelist():
                        with z.open(filename) as f:
                            df = pd.read_csv(f, low_memory=False)
                            # Robust column handling
                            df.columns = [c.strip() for c in df.columns]
                            
                            # Find Market and Date columns
                            market_col = [c for c in df.columns if 'Market_and_Exchange_Names' in c]
                            date_col = [c for c in df.columns if 'Report_Date_as' in c]
                            
                            if not market_col or not date_col:
                                print(f"Warning: Could not find required columns in {filename}")
                                continue
                                
                            df_wti = df[df[market_col[0]].isin(WTI_MARKET_NAMES)].copy()
                            if not df_wti.empty:
                                df_wti['Report_Date'] = pd.to_datetime(df_wti[date_col[0]]).dt.floor('s').astype('datetime64[s]')
                                all_data.append(df_wti)
            else:
                print(f"Failed to download {url}")
        except Exception as e:
            print(f"Error downloading {url}: {e}")
    
    if not all_data:
        return pd.DataFrame()
    
    combined_df = pd.concat(all_data, ignore_index=True)
    
    # Aggregate by date to handle multiple matching markets (e.g. WTI vs WTI Financial)
    # Sum positions, take first price
    agg_dict = {
        'M_Money_Positions_Long_All': 'sum',
        'M_Money_Positions_Short_All': 'sum',
        'Prod_Merc_Positions_Long_All': 'sum',
        'Prod_Merc_Positions_Short_All': 'sum',
        'Swap_Positions_Long_All': 'sum',
        'Swap__Positions_Short_All': 'sum',
        'Other_Rept_Positions_Long_All': 'sum',
        'Other_Rept_Positions_Short_All': 'sum',
        'Open_Interest_All': 'sum'
    }
    
    # Ensure all columns exist before agg
    available_cols = [c for c in agg_dict.keys() if c in combined_df.columns]
    agg_dict = {c: agg_dict[c] for c in available_cols}

    combined_df = combined_df.groupby('Report_Date').agg(agg_dict).reset_index()
    combined_df = combined_df.sort_values('Report_Date')
    return combined_df

def get_wti_price_data(start_date, end_date):
    print(f"Fetching WTI price data from {start_date} to {end_date}...")
    wti = yf.Ticker(WTI_SYMBOL)
    df_price = wti.history(start=start_date, end=end_date)
    df_price.index = pd.to_datetime(df_price.index).tz_localize(None).floor('s').astype('datetime64[s]')
    return df_price[['Close', 'Volume']]

def calculate_metrics(df):
    print("Calculating financial metrics...")
    # 1. Net Positions for all 4 categories
    df['MM_Net_Pos'] = df['M_Money_Positions_Long_All'] - df['M_Money_Positions_Short_All']
    df['Comm_Net_Pos'] = df['Prod_Merc_Positions_Long_All'] - df['Prod_Merc_Positions_Short_All']
    
    # Handle the double underscore quirk for Swap
    swap_long = df['Swap_Positions_Long_All'] if 'Swap_Positions_Long_All' in df.columns else 0
    swap_short = df['Swap__Positions_Short_All'] if 'Swap__Positions_Short_All' in df.columns else 0
    df['Swap_Net_Pos'] = swap_long - swap_short
    
    df['Other_Net_Pos'] = df['Other_Rept_Positions_Long_All'] - df['Other_Rept_Positions_Short_All']
    
    # Z-Score (52-week rolling) for MM (Most important for sentiment)
    window = 52
    df['MM_Net_ZScore'] = (df['MM_Net_Pos'] - df['MM_Net_Pos'].rolling(window=window).mean()) / df['MM_Net_Pos'].rolling(window=window).std()
    
    # COT Index (0-100)
    df['MM_Net_Index'] = (df['MM_Net_Pos'] - df['MM_Net_Pos'].rolling(window=window).min()) / \
                         (df['MM_Net_Pos'].rolling(window=window).max() - df['MM_Net_Pos'].rolling(window=window).min()) * 100

    return df

def main():
    # 1. COT Data
    df_cot = download_cot_data()
    if df_cot.empty:
        print("No COT data found.")
        return

    # 2. Price Data
    start_date = df_cot['Report_Date'].min().strftime('%Y-%m-%d')
    end_date = datetime.now().strftime('%Y-%m-%d') # Today
    df_price = get_wti_price_data(start_date, end_date)
    
    # 3. Merge
    # We want weekly volume, so let's sum volume by week before merging
    df_price_weekly = df_price.resample('W-TUE').agg({'Close': 'last', 'Volume': 'sum'})
    
    df_merged = pd.merge(df_cot, df_price_weekly, left_on='Report_Date', right_index=True, how='left')
    df_merged = df_merged.sort_values('Report_Date')
    
    # 4. Metrics
    df_final = calculate_metrics(df_merged)
    
    # 5. Financial Engineering: Correlation (MM vs Price)
    df_final['Corr_Price_MM'] = df_final['Close'].rolling(12).corr(df_final['MM_Net_Pos'])
    
    # 6. Save to JSON
    cols = [
        'Report_Date', 'Close', 'Volume',
        'MM_Net_Pos', 'Comm_Net_Pos', 'Swap_Net_Pos', 'Other_Net_Pos',
        'MM_Net_ZScore', 'MM_Net_Index', 'Open_Interest_All', 'Corr_Price_MM'
    ]
    df_export = df_final[cols].tail(156).copy() # Last 3 years
    df_export['Report_Date'] = df_export['Report_Date'].dt.strftime('%Y-%m-%d')
    
    # Round values
    df_export = df_export.round(4)
    
    result = df_export.to_dict(orient='records')
    # Manually fix NaNs for JSON compliance
    for row in result:
        for k, v in row.items():
            if pd.isna(v):
                row[k] = None
    
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, 'w') as f:
        json.dump(result, f, indent=4)
    
    print(f"Data saved to {OUTPUT_PATH}")

if __name__ == "__main__":
    main()
