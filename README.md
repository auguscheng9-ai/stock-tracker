# 愛山林(2540) 股價追蹤儀表板 — 自動更新版

## 資料夾結構

```
stock-2540/
├── index.html               ← 儀表板主頁（放到 GitHub Pages 即可分享）
├── requirements.txt
├── data/
│   ├── real_ohlcv.json      ← K線歷史資料（GitHub Actions 每日更新）
│   ├── sinopac_chips.json   ← 當日分點資料（GitHub Actions 每日更新）
│   └── sinopac_history.json ← 歷史分點累計
├── scripts/
│   ├── fetch_ohlcv.py       ← 抓 Yahoo Finance K線
│   └── fetch_chips.py       ← 抓 sinopac 當日分點
└── .github/workflows/
    └── daily_update.yml     ← 每日 15:35 自動執行
```

---

## 一次性設定（只需做一次）

### Step 1：建立 GitHub repo

1. 前往 https://github.com/new
2. 建立 repo，命名為 `stock-2540`，選 **Public**
3. 把這個資料夾的所有內容上傳（或 `git push`）

### Step 2：開啟 GitHub Pages

1. repo 頁面 → Settings → Pages
2. Source 選 `Deploy from a branch`
3. Branch 選 `main`，目錄選 `/ (root)`
4. 儲存後取得網址：`https://你的帳號.github.io/stock-2540/`

### Step 3：修改 index.html 的 GitHub 設定

開啟 `index.html`，找到這一行（約第 750 行）：

```javascript
const GH_REPO = 'YOUR_GITHUB_NAME/stock-2540';
```

把 `YOUR_GITHUB_NAME` 改成你的 GitHub 帳號，例如：

```javascript
const GH_REPO = 'john123/stock-2540';
```

存檔後 push 到 GitHub。

### Step 4：GitHub Actions 會自動跑

- 每週一至五 15:35 台灣時間自動執行
- 抓取 K線 + sinopac 分點
- commit 並 push 更新後的 JSON

---

## 手動測試

在 GitHub repo 頁面：
1. Actions → `2540 每日資料更新`
2. 點「Run workflow」→「Run workflow」
3. 看執行結果是否成功

---

## 工作原理

```
每日 15:35（台灣）
        │
GitHub Actions 自動執行
        │
  ┌─────┴──────┐
  │            │
fetch_ohlcv.py  fetch_chips.py
yfinance        sinopac
  │            │
  └─────┬──────┘
        │
data/*.json 更新
        │
git commit & push
        │
GitHub Pages 靜態檔案更新
        │
瀏覽器開啟 index.html
fetch 最新 JSON → 重繪圖表
```

---

## 注意事項

- **sinopac 分點**：若 sinopac 網站改版，`fetch_chips.py` 可能需要調整解析邏輯
- **休市日**：週一至五自動跑，但若遇國定假日 yfinance 無資料會保留舊值，sinopac fetch 失敗不影響 K線顯示
- **CORS 限制**：`index.html` 從 GitHub raw URL 取資料，瀏覽器直接開本機 HTML 檔案會被 CORS 擋住。請用 GitHub Pages 或本機 HTTP server（`python -m http.server 8080`）開啟
