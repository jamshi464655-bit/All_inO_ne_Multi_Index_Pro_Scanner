import streamlit as st
import yfinance as yf
import pandas as pd
from datetime import datetime
import time

# --- PAGE SETUP ---
st.set_page_config(page_title="Ultimate Multi-Index Pro Scanner", layout="wide")

# --- CSS STYLING ---
st.markdown("""
<style>
    .stApp { background-color: #0b0e14; color: #ffffff; }
    .card { background-color: #161b22; padding: 12px; border-radius: 12px; border: 1px solid #30363d; text-align: center; margin-bottom: 10px; }
    .top-bar { display: flex; justify-content: space-around; background: #1f2937; padding: 10px; border-radius: 10px; margin-bottom: 15px; border: 1px solid #3b82f6; align-items: center; }
    .levels-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 4px; margin: 8px 0; font-size: 10px; }
    .res { color: #ff7b72; font-weight: bold; }
    .sup { color: #44cf6c; font-weight: bold; }
    .strike-table { width: 100%; font-size: 11px; border-collapse: collapse; margin-top: 8px; border-radius: 5px; overflow: hidden; }
    .strike-table td { padding: 5px; border: 1px solid #30363d; text-align: center; }
    .itm { background-color: #1c2a1e; color: #44cf6c; }
    .atm { background-color: #262c36; color: #ffab70; font-weight: bold; }
    .otm { color: #8b949e; }
    .chart-btn { display: inline-block; padding: 4px 8px; margin: 2px; border-radius: 5px; text-decoration: none; font-size: 10px; font-weight: bold; border: 1px solid #58a6ff; color: #58a6ff; }
    
    /* Heatmap Styling */
    .heatmap-container { background: #0d1117; padding: 15px; border-radius: 12px; border: 1px solid #333; margin-top: 5px; }
    .stock-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(85px, 1fr)); gap: 5px; }
    .stock-box { padding: 8px 4px; border-radius: 6px; font-size: 10px; font-weight: bold; text-align: center; border: 1px solid #222; }
    .pos { background-color: #1c2a1e; color: #44cf6c; border-color: #44cf6c; }
    .neg { background-color: #2a1c1c; color: #ff7b72; border-color: #ff7b72; }
</style>
""", unsafe_allow_html=True)

# Nifty 50 Tickers for Heatmap
NIFTY_50_TICKERS = [
    "ADANIENT.NS", "ADANIPORTS.NS", "APOLLOHOSP.NS", "ASIANPAINT.NS", "AXISBANK.NS",
    "BAJAJ-AUTO.NS", "BAJFINANCE.NS", "BAJAJFINSV.NS", "BPCL.NS", "BHARTIARTL.NS",
    "BRITANNIA.NS", "CIPLA.NS", "COALINDIA.NS", "DIVISLAB.NS", "DRREDDY.NS",
    "EICHERMOT.NS", "GRASIM.NS", "HCLTECH.NS", "HDFCBANK.NS", "HDFCLIFE.NS",
    "HEROMOTOCO.NS", "HINDALCO.NS", "HINDUNILVR.NS", "ICICIBANK.NS", "ITC.NS",
    "INDUSINDBK.NS", "INFY.NS", "JSWSTEEL.NS", "KOTAKBANK.NS", "LTIM.NS",
    "LT.NS", "M&M.NS", "MARUTI.NS", "NESTLEIND.NS", "NTPC.NS",
    "ONGC.NS", "POWERGRID.NS", "RELIANCE.NS", "SBILIFE.NS", "SBIN.NS",
    "SUNPHARMA.NS", "TCS.NS", "TATACONSUM.NS", "TATAMOTORS.NS", "TATASTEEL.NS",
    "TECHM.NS", "TITAN.NS", "ULTRACEMCO.NS", "UPL.NS", "WIPRO.NS"
]

def get_index_details(ticker):
    try:
        data = yf.download(ticker, period="2d", interval="15m", progress=False)
        if not data.empty:
            if isinstance(data.columns, pd.MultiIndex): data.columns = data.columns.get_level_values(0)
            h, l, c = data['High'].iloc[-2], data['Low'].iloc[-2], data['Close'].iloc[-2]
            p = (h + l + c) / 3
            curr = data['Close'].iloc[-1]
            # Convert to scalar if it's a series
            curr_val = float(curr) if isinstance(curr, pd.Series) else curr
            return {
                "curr": round(curr_val, 2),
                "R1": round(float(2*p - l), 2), "S1": round(float(2*p - h), 2),
                "R2": round(float(p + (h-l)), 2), "S2": round(float(p - (h-l)), 2)
            }
    except: pass
    return None

def fetch_nifty50_heatmap():
    try:
        df = yf.download(NIFTY_50_TICKERS, period="2d", interval="1d", progress=False)['Close']
        if not df.empty:
            change = ((df.iloc[-1] - df.iloc[-2]) / df.iloc[-2]) * 100
            return change
    except: pass
    return None

def get_option_chain(price, name):
    base = 25 if "MIDCAP" in name else 100 if "BANK" in name else 50
    atm = round(price / base) * base
    html = "<table class='strike-table'>"
    for i in range(-1, 2):
        s = int(atm + (i * base))
        style = "itm" if s < atm else "atm" if s == atm else "otm"
        label = "ITM" if s < atm else "ATM" if s == atm else "OTM"
        html += f"<tr class='{style}'><td>{label}</td><td>{s}</td></tr>"
    return html + "</table>"

def main():
    st.markdown("<h2 style='text-align: center;'>🎯 All-in-One Multi-Index Master Scanner</h2>", unsafe_allow_html=True)
    
    indices_config = [
        {"name": "NIFTY 50", "ticker": "^NSEI", "sym": "NIFTY"},
        {"name": "BANK NIFTY", "ticker": "^NSEBANK", "sym": "BANKNIFTY"},
        {"name": "FINNIFTY", "ticker": "NIFTY_FIN_SERVICE.NS", "sym": "FINNIFTY"},
        {"name": "MIDCAP NIFTY", "ticker": "NIFTY_MID_SELECT.NS", "sym": "MIDCPNIFTY"}
    ]
    
    # Fix for INDIA VIX error
    try:
        vix_data = yf.download("^INDIAVIX", period="1d", interval="1m", progress=False)['Close']
        vix_val = float(vix_data.iloc[-1]) if not vix_data.empty else 18.00
    except:
        vix_val = 18.00

    heatmap_data = fetch_nifty50_heatmap()

    st.markdown(f"""
    <div class="top-bar">
        <span>🌏 MARKET: <b style="color:#44cf6c;">LIVE UPDATE</b></span>
        <span>📊 INDIA VIX: <b style="color:#ff7b72;">{vix_val:.2f}</b></span>
        <span>🕒 LAST REFRESH: {datetime.now().strftime('%H:%M:%S')}</span>
    </div>
    """, unsafe_allow_html=True)

    cols = st.columns(4)
    for i, idx in enumerate(indices_config):
        data = get_index_details(idx['ticker'])
        if data:
            with cols[i]:
                st.markdown(f"""
                <div class="card">
                    <h4 style="color:#8b949e; margin:0;">{idx['name']}</h4>
                    <h2 style="margin:5px 0;">{data['curr']}</h2>
                    <a href="https://www.tradingview.com/chart/?symbol=NSE:{idx['sym']}" target="_blank" class="chart-btn">Spot Chart</a>
                    <div style="background:#0d1117; padding:8px; border-radius:10px; border:1px solid #333; margin-top:8px;">
                        <div class="levels-grid">
                            <span class="res">R2: {data['R2']}</span><span class="res">R1: {data['R1']}</span>
                            <span class="sup">S1: {data['S1']}</span><span class="sup">S2: {data['S2']}</span>
                        </div>
                    </div>
                    {get_option_chain(data['curr'], idx['name'])}
                </div>
                """, unsafe_allow_html=True)

    st.markdown("<h3 style='text-align: center; color: #ffab70; margin-top: 10px;'>📈 Nifty 50 Heatmap (Splitted)</h3>", unsafe_allow_html=True)
    if heatmap_data is not None:
        mid_point = len(heatmap_data) // 2
        hm_cols = st.columns(2)
        for j, part in enumerate([heatmap_data.iloc[:mid_point], heatmap_data.iloc[mid_point:]]):
            with hm_cols[j]:
                st.markdown('<div class="heatmap-container"><div class="stock-grid">', unsafe_allow_html=True)
                for stock, change in part.items():
                    symbol = stock.replace(".NS", "")
                    color_class = "pos" if change >= 0 else "neg"
                    st.markdown(f'<div class="stock-box {color_class}">{symbol}<br>{change:+.2f}%</div>', unsafe_allow_html=True)
                st.markdown('</div></div>', unsafe_allow_html=True)

    time.sleep(30)
    st.rerun()

if __name__ == "__main__":
    main()