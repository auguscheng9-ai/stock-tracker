"""
fetch_chips.py
每日收盤後自動執行：從 sinopac 抓 2540 當日分點資料，
輸出到 data/sinopac_chips.json。
此腳本整合 sinopac_collector 的核心邏輯，可在 GitHub Actions 環境執行。
"""
import json, sys, re, time, datetime
from pathlib import Path

DATA_FILE = Path(__file__).parent.parent / "data" / "sinopac_chips.json"
HISTORY_FILE = Path(__file__).parent.parent / "data" / "sinopac_history.json"

STOCK_ID = "2540"

def fetch_sinopac_chips(stock_id: str, trade_date: str = None) -> list[dict]:
    """
    抓取 sinopac 分點資料。
    trade_date: "2026/04/30" 格式，None 表示今天。
    """
    try:
        import requests
        from bs4 import BeautifulSoup
    except ImportError:
        print("[ERROR] pip install requests beautifulsoup4", file=sys.stderr)
        sys.exit(1)

    if trade_date is None:
        today = datetime.date.today()
        trade_date = today.strftime("%Y/%m/%d")

    print(f"[INFO] 抓取 {stock_id} 分點資料 ({trade_date})...")

    # sinopac 行情 iframe URL
    url = (
        f"https://stock.sinopac.com/stock/basic/chip/branch-holders.aspx"
        f"?code={stock_id}&date={trade_date.replace('/','')}"
    )

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Referer": "https://stock.sinopac.com/",
        "Accept": "text/html,application/xhtml+xml",
    }

    try:
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
    except Exception as e:
        print(f"[ERROR] 請求失敗：{e}", file=sys.stderr)
        return []

    soup = BeautifulSoup(resp.text, "html.parser")
    rows = []

    # 解析買超 / 賣超表格
    tables = soup.find_all("table")
    for table in tables:
        side = None
        caption = table.find("caption")
        if caption:
            text = caption.get_text()
            if "買超" in text:
                side = "buy"
            elif "賣超" in text:
                side = "sell"
        if side is None:
            continue

        for i, tr in enumerate(table.find_all("tr")):
            tds = tr.find_all(["td", "th"])
            if not tds or len(tds) < 3:
                continue
            texts = [td.get_text(strip=True) for td in tds]
            # 第一欄是排名（數字），跳過表頭
            if not texts[0].isdigit():
                continue
            try:
                rank = int(texts[0])
                branch = texts[1]
                net_lot = int(texts[2].replace(",", "").replace("+", ""))
                ratio = float(texts[3].replace("%", "")) if len(texts) > 3 else 0
            except (ValueError, IndexError):
                continue

            rows.append({
                "stock_id":   stock_id,
                "trade_date": trade_date,
                "branch_name": branch,
                "side":       side,
                "rank":       rank,
                "net_lot":    net_lot,
                "ratio_pct":  ratio,
                "source":     "SINOPAC",
            })

    if not rows:
        print(f"[WARN] 未解析到任何分點資料（可能是休市或格式異動）")
    else:
        print(f"[OK] 解析到 {len(rows)} 筆分點資料")

    return rows


def save_chips(rows: list[dict], trade_date: str):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

    # 當日分點（儀表板即時顯示）
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)
    print(f"[OK] 已寫入 {DATA_FILE}")

    # 累積歷史（可選：留存每日分點）
    history = {}
    if HISTORY_FILE.exists():
        with open(HISTORY_FILE, encoding="utf-8") as f:
            history = json.load(f)
    history[trade_date] = rows
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, separators=(",", ":"))
    print(f"[OK] 歷史分點已更新（共 {len(history)} 天）")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=None, help="交易日期 YYYY/MM/DD，預設今天")
    args = parser.parse_args()

    rows = fetch_sinopac_chips(STOCK_ID, trade_date=args.date)
    if rows:
        trade_date = rows[0]["trade_date"]
        save_chips(rows, trade_date)
    else:
        print("[WARN] 無資料，跳過寫入（可能今日休市）")
        sys.exit(0)
