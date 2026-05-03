"""
fetch_ohlcv.py
每日收盤後自動執行：從 Yahoo Finance 抓 2540.TW 完整 K線，
合併到 data/real_ohlcv.json，保留所有歷史資料。
"""
import json, sys
from pathlib import Path
from datetime import datetime, date

DATA_FILE = Path(__file__).parent.parent / "data" / "real_ohlcv.json"

def fetch_yfinance(ticker="2540.TW", period="1y"):
    try:
        import yfinance as yf
    except ImportError:
        print("[ERROR] 請先 pip install yfinance", file=sys.stderr)
        sys.exit(1)

    print(f"[INFO] 從 Yahoo Finance 下載 {ticker} ({period})...")
    tk = yf.Ticker(ticker)
    df = tk.history(period=period)
    if df.empty:
        print("[ERROR] yfinance 回傳空資料", file=sys.stderr)
        sys.exit(1)

    rows = []
    for idx, row in df.iterrows():
        d = idx.date() if hasattr(idx, 'date') else date.fromisoformat(str(idx)[:10])
        rows.append({
            "date":   d.isoformat(),
            "open":   round(float(row["Open"]),  2),
            "high":   round(float(row["High"]),  2),
            "low":    round(float(row["Low"]),   2),
            "close":  round(float(row["Close"]), 2),
            "volume": int(row["Volume"]),
        })
    return rows

def merge_and_save(new_rows: list[dict]):
    """讀取現有 JSON，合併新資料（以 date 為 key 去重），排序後寫回"""
    existing = []
    if DATA_FILE.exists():
        with open(DATA_FILE, encoding="utf-8") as f:
            existing = json.load(f)

    # 合併：new_rows 覆蓋同一天的舊資料
    merged = {r["date"]: r for r in existing}
    for r in new_rows:
        merged[r["date"]] = r

    sorted_data = sorted(merged.values(), key=lambda x: x["date"])

    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted_data, f, ensure_ascii=False, separators=(",", ":"))

    latest = sorted_data[-1]
    print(f"[OK] 合計 {len(sorted_data)} 筆 | 最新：{latest['date']} 收盤 {latest['close']}")
    return sorted_data

if __name__ == "__main__":
    new_rows = fetch_yfinance("2540.TW", period="1y")
    merge_and_save(new_rows)
