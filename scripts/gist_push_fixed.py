# gist_push.py
# 用途：讀取 output/branch_daily_sinopac.csv，篩選指定股票，推送到 GitHub Gist
# 執行方式：
#   python gist_push.py --stock 2540
#   python gist_push.py --stock 2330
#   python gist_push.py --stock 2540 --date 2026-04-30
import os, json, csv, sys, argparse
from pathlib import Path
import urllib.request, urllib.error

# ════════════════════════════════════════════════════════
# ★ 只需填這兩行
GITHUB_TOKEN = "ghp_你的TOKEN"
GIST_ID      = "你的GIST_ID"
# ════════════════════════════════════════════════════════

GIST_FILENAME = "chips.json"
BASE_DIR  = Path(__file__).parent                    # 測試分點\
CSV_PATH  = BASE_DIR / "output" / "branch_daily_sinopac.csv"

def read_stock(stock_id: str, trade_date: str | None) -> list[dict]:
    """從 branch_daily_sinopac.csv 篩出指定股票（和日期）的分點資料"""
    if not CSV_PATH.exists():
        print(f"[ERROR] 找不到 CSV：{CSV_PATH}", file=sys.stderr)
        sys.exit(1)

    rows = []
    with open(CSV_PATH, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["stock_id"].strip() != stock_id:
                continue
            if trade_date and row["trade_date"].strip() != trade_date:
                continue
            rows.append(row)

    if not rows:
        # 沒有指定日期時，取最新一天
        if not trade_date:
            with open(CSV_PATH, encoding="utf-8-sig") as f:
                all_rows = [r for r in csv.DictReader(f) if r["stock_id"].strip()==stock_id]
            if all_rows:
                latest_date = max(r["trade_date"].strip() for r in all_rows)
                rows = [r for r in all_rows if r["trade_date"].strip()==latest_date]
                print(f"[INFO] 使用最新交易日：{latest_date}")

    return rows

def to_json(rows: list[dict]) -> list[dict]:
    """只保留儀表板需要的欄位"""
    out = []
    for r in rows:
        out.append({
            "stock_id":   r.get("stock_id","").strip(),
            "trade_date": r.get("trade_date","").strip(),
            "branch_name":r.get("branch_name","").strip(),
            "side":       r.get("side","").strip(),
            "rank":       r.get("rank","").strip(),
            "net_lot":    r.get("net_lot","").strip(),
            "ratio_pct":  r.get("ratio_pct","").strip(),
        })
    return out

def push_to_gist(data: list[dict]) -> bool:
    payload = {
        "description": f"台股分點 {data[0]['stock_id']} {data[0]['trade_date']} — 自動更新",
        "files": {
            GIST_FILENAME: {
                "content": json.dumps(data, ensure_ascii=False, indent=2)
            }
        }
    }
    url = f"https://api.github.com/gists/{GIST_ID}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        method="PATCH",
        headers={
            "Authorization": f"token {GITHUB_TOKEN}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
    )
    try:
        with urllib.request.urlopen(req) as resp:
            result = json.loads(resp.read())
            # 取穩定 URL（去掉 commit hash）
            raw = result["files"][GIST_FILENAME]["raw_url"]
            stable = raw.split("/raw/")[0] + "/raw/" + GIST_FILENAME
            print(f"\n✅ 推送成功！共 {len(data)} 筆")
            print(f"\n★ 穩定 Raw URL（貼到儀表板「分點」設定）：")
            print(f"   {stable}\n")
            return True
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print(f"[ERROR] HTTP {e.code}: {body}", file=sys.stderr)
        if e.code == 401:
            print("→ Token 無效，請到 github.com/settings/tokens 重新產生，勾選 gist 權限")
        elif e.code == 404:
            print("→ Gist ID 不存在，請確認 GIST_ID")
        return False

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stock", default="2540", help="股票代號（預設 2540）")
    parser.add_argument("--date",  default=None,   help="交易日期 YYYY-MM-DD（預設最新）")
    args = parser.parse_args()

    print(f"[INFO] 讀取 {args.stock} 分點資料 ({'最新' if not args.date else args.date})...")
    rows = read_stock(args.stock, args.date)

    if not rows:
        print(f"[WARN] CSV 裡沒有 {args.stock} 的資料，請確認 tw_chip_collector_sinopac.py 是否已跑完")
        sys.exit(1)

    data = to_json(rows)
    buy  = [r for r in data if r["side"]=="buy"]
    sell = [r for r in data if r["side"]=="sell"]
    print(f"[INFO] 找到 {len(data)} 筆：買超 {len(buy)} 筆 / 賣超 {len(sell)} 筆，日期 {data[0]['trade_date']}")

    push_to_gist(data)

if __name__ == "__main__":
    main()
