# food-recommendation-ui — 專案說明 (DESC)

## 專案摘要
- 名稱：food-recommendation-ui
- 目的：根據使用者定位與心情（mood）提供即時餐廳推薦，使用 Google Places Text Search 抓取餐廳資料，並由 OpenAI 生成推薦文案。
- 主要 app：`recommendations`

## 功能範圍（本階段）
- 支援：心情選餐廳流程（首頁 `/`）：定位 → 心情/動機/價位/距離 → 即時推薦（使用 Google Places Text Search 與商家照片端點）
- 支援：收藏功能與用餐回饋（`FavoriteRestaurant`, `MealFeedback`）
- 不支援：拍照上傳、食物辨識、食物日記等照片相關功能（請勿新增相應路由或資料表）

## Places API 使用限制
- 僅允許 `places:searchText`（Text Search）與商家照片端點。
- API 金鑰僅存放於後端 `.env`，前端不得直接呼叫 Google。
- 不可新增 Routes API、Geocoding API 或其他付費地圖/定位 API。
- 導航連結僅以 `https://www.google.com/maps/dir/...` 字串組成，不需呼叫其他地圖 API。

## 目前路由（重要）
- `/`：首頁（心情選餐廳流程，需登入）
- `/recommend/`：即時推薦 API（POST，需登入）
- `/recommend/widen/`：放寬搜尋補足 API（POST，需登入）
- `/photo/`：Google Places 商家照片代理（GET，需登入）
- `/favorites/`：使用者收藏清單（需登入）
- `/favorites/toggle/`：收藏/取消收藏 API（POST，需登入）
- `/register/`、`/login/`、`/logout/`、`/password-reset/` 系列路由
- `/admin/`：Django Admin

（如新增路由，請同步更新 README 的「目前擁有的路由」清單）

## 技術堆疊
- Python 3.14
- Django 6.0
- SQLite（本機開發用 `db.sqlite3`，不加入 git）
- 前端：靜態檔案位於 `static/recommendations/`，模板在 `templates/recommendations/`。

## 本機啟動（快速）
Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py runserver
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver
```

啟動後開啟：

```
http://127.0.0.1:8000/
```

## 開發規範重點
- 不要把 `db.sqlite3`、`.env`、或 secrets 推上 git。
- 新增或修改 migration 時，務必通知團隊並提供影響說明。
- 若新增套件，更新 `requirements.txt` 並說明原因。
- 提交前至少執行：

```bash
python manage.py check
```

## 其他參考
- 專案 Agent 指南：`AGENTS.md`
- UI/設計文件：`docs/screens/` 與 `docs/components/`

---
檔案自動產生：如需調整內容或加入更多細節，請告訴我要補充的欄位。