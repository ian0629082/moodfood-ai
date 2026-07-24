# Food Recommendation — Agent Guide

Django + Supabase PostgreSQL 專案（MoodFood AI）：以「心情」為核心的餐廳推薦與飲食紀錄 Web App。核心主線是「心情選餐廳」，並已擴充扭蛋機、用餐回饋星等、每週心情、飲食紀錄+AI 卡路里等功能。

## 專案範圍

已開放開發（皆需登入）：
- 心情選餐廳（首頁 `/`）：定位 → 心情/動機/價位/距離 → 透過 Google Places API (New) 抓即時餐廳資料，並由 OpenAI 生成推薦文案（3 間餐廳），支援未選中時的次輪放寬推薦
- 命運扭蛋機：5 公里內排除指定類別後隨機抽一家，每日 3 抽（後端 `GachaDraw` 跨裝置一致）
- 餐廳收藏（`FavoriteRestaurant`）
- 用餐回饋星等（`MealFeedback`）→ 高評分餐廳頁、是否重複推薦
- 每週心情（`DailyMoodRecord`）：圓餅圖、七天時間軸、AI 心情提醒
- 飲食紀錄 + AI 卡路里（`MealRecord` + `MealPhoto`）：使用者拍照上傳餐點（每筆 1~3 張），交由 OpenAI 影像辨識估算熱量，並記錄餐廳/食物/金額/日期與每週統計
- 會員：註冊、登入、登出、Email 驗證碼密碼重設

範圍提醒：
- 「拍照記錄食物／卡路里」原列為暫不實作，團隊已在 `feature/diet-record`（commit `1d844ae`）解除限制並改版為「飲食紀錄」，現為正式功能，沿用既有流程即可。
- 不要再擴充成食物社群、菜色辨識分類、多人共享日記等新方向，除非 issue 或整合者明確同意。

Places API 使用範圍（2026-07-07 團隊已同意解除原本的全面禁用）：
- 只允許 `places:searchText`（Text Search）與商家照片端點，金鑰只存在後端 `.env`，前端從不直接呼叫 Google
- 仍然**不可**新增 Routes API、Geocoding API 或其他付費地圖/定位 API
- 餐廳導航連結用 `https://www.google.com/maps/dir/...` 純組字串產生，不呼叫任何地圖 API

舊版「手動填 `latitude`/`longitude` + 卡片內嵌地圖」的做法已移除；首頁不再使用本機 `Restaurant`、`FoodCategory`、`Mood` 或 `UserMoodFoodPreference` 資料表。

## 技術規格

- Python 3.14
- Django 6.0
- Supabase PostgreSQL（所有組員共用同一個開發資料庫）
- 主要 app：`recommendations`
- 專案設定：`config`
- 文字檔統一使用 UTF-8

## Supabase 共用資料庫說明

所有組員的 Django 都連到同一個 Supabase PostgreSQL 開發資料庫。`.env.example` 提供 Session pooler 的非敏感參數；Database password 由專案管理者透過私密管道提供，只能放在各自未追蹤的 `.env`。

資料表結構只用 Django migrations 管理，不可用 Supabase SQL Editor 或 Table Editor 手動修改 schema。新增、修改或刪除 migration 檔案時，必須立即通知所有組員，並由一位整合者協調執行 `python manage.py migrate`，不可多人同時操作共用資料庫。通知內容至少包含：
- 哪些 migration 檔案有變
- 影響哪些 model 或資料表
- migration 是否已由整合者套用到 Supabase
- 是否需要清掉本機測試資料

注意：
- 不要把 `.env` 或 Database password 加進 git。
- 共用資料庫中的測試資料所有組員都看得到，建立或刪除前要先協調。
- 如果資料表結構有變，請用 Django migration 管理，不要手動修改 Supabase schema。

## 第一次把專案拉下來後

Windows PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# 向專案管理者取得 Supabase Database password，填入 .env 的 DB_PASSWORD
python manage.py migrate
python manage.py runserver
```

如果 PowerShell 擋下啟動虛擬環境，先執行：

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

macOS / Linux：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
# 向專案管理者取得 Supabase Database password，填入 .env 的 DB_PASSWORD
python manage.py migrate
python manage.py runserver
```

啟動後開啟：

```text
http://127.0.0.1:8000/
```

## 第二次之後更新專案

每次開始工作前先同步主分支：

```bash
git switch main
git pull origin main
```

如果 `requirements.txt` 有更新：

```bash
python -m pip install -r requirements.txt
```

如果有人新增或修改 migrations，先確認整合者是否已套用到共用 Supabase；需要執行時由團隊協調，避免同時操作：

```bash
python manage.py migrate
```

最後再跑：

```bash
python manage.py runserver
```

如果只是 server 停掉，要重新開頁面，Windows PowerShell 請執行：

```powershell
.\.venv\Scripts\Activate.ps1
python manage.py runserver
```

如果你已經在專案資料夾，而且終端機前面有看到 `(.venv)`，代表虛擬環境已啟動，只需要執行：

```powershell
python manage.py runserver
```

啟動後開啟：`http://127.0.0.1:8000/`

## Git Flow

1. 每個新功能都從 `main` 開新分支，不直接在 `main` 開發。
2. 分支命名：
   - `feature/功能名稱`：新功能，例如 `feature/mood-filter`
   - `fix/問題名稱`：修 bug，例如 `fix/budget-validation`
   - `docs/文件名稱`：文件，例如 `docs/readme-flow`

3.1 開始新功能：

```bash
git switch main
git pull origin main
git switch -c feature/your-feature-name
```

3.2 正在開發中的分支，就要把最新 main 合進來：

```bash
git switch main
git pull origin main

git switch feature/自己的分支
git merge main
```

4. 每次提交前，先更新 main，並把最新 main 合併到自己的功能分支：

```bash
git switch main
git pull origin main

git switch feature/自己的分支
git merge main
```
如果有衝突，先解決衝突，再提交：

```bash
git status
git add .
git commit -m "feat: describe your change"
```

5. 完成功能後推上遠端：

```bash
git push origin feature/your-feature-name
```

6. 推上去後立即通知整合者 merge，訊息要包含：
   - 分支名稱
   - 做了什麼
   - 有沒有 migration
   - 有沒有新增套件
   - 如何測試
   - 如果有 migration，必須同步通知所有組員，並說明是否已由整合者套用到共用 Supabase

7. 整合者 merge 完成後，下一個功能要重新從最新 `main` 開新分支。

## Vibe Coding 規範

給 AI 或組員的 prompt 必須遵守：

- 先讀 README，再讀相關檔案，不可直接大改架構。
- 不可改專案根路由規則：首頁 `/` 由 `recommendations.urls` 管理。
- 「飲食紀錄／拍照卡路里」已是正式功能（`MealRecord`、`MealPhoto`、`recommendations/services/calorie_client.py`）；沿用既有流程即可，不要再擴充成食物社群、圖片辨識菜色分類等新方向，除非整合者同意。
- Google Places API 僅限心情選餐廳即時推薦與扭蛋機使用（`recommendations/services/places_client.py`、`gacha.py`），且僅限 Text Search 與商家照片端點；不可新增 Routes API、Geocoding API 或其他付費地圖 API。
- OpenAI 僅限推薦文案（`llm_client.py`）與餐點照片卡路里估算（`calorie_client.py`）使用，金鑰只放後端 `.env`。
- 不可提交 `.venv/`、`db.sqlite3`、`.env`、log、快取檔。
- 不可把 Secret Key、API Key、帳號密碼寫進 repo。
- 不可把 UTF-8 中文檔案另存成 Big5、ANSI 或其他編碼。
- 不可直接改 `main`，每個功能都要開新分支。
- 不可無原因改別人的檔案或做大型重構。
- UI 先維持目前的單頁工作台風格，不新增 landing page。
- 新增 URL 時必須同步更新 README 的 "目前擁有的路由" 清單，讓組員知道新的頁面或 API 路徑。
- 新 model 要有 migration；若需要初始資料，需另外提供 seed 或資料建立方式，並在通知整合者時說明。
- 新增、修改或刪除 migration 後，必須通知所有組員，並由整合者協調套用到共用 Supabase。
- 新套件要更新 `requirements.txt`，並說明為什麼需要。
- 修改行為後至少跑 `python manage.py check`。

## 路由規則

固定規則：
- 首頁 `/` 由 `recommendations.urls` 管理，不要移到其他 app。
- `/admin/` 保留給 Django Admin，不放一般使用者功能。

目前擁有的路由（完整清單以 README「目前擁有的路由」為準）：
- `/`：心情選餐廳首頁，定位→會員資料→心情/動機/價位/距離→即時推薦結果（需登入）
- `/recommend/`：即時推薦 API（POST），處理首輪與「換一批」（需登入）
- `/recommend/widen/`：保底不足時的「放寬搜尋」補足 API（POST，需登入）
- `/recommend/select/`：記錄選定餐廳、建立待評分回饋 API（POST，需登入）
- `/feedback/pending/`：查詢尚未評分的用餐回饋 API（GET，需登入）
- `/feedback/rate/`：送出用餐星等評分 API（POST，需登入）
- `/high-ratings/`：高評分餐廳頁（GET，需登入）
- `/moods/weekly/`：每週心情圓餅圖、七天時間軸與 AI 心情提醒（GET，需登入）
- `/api/moods/weekly/`：指定日期所在週的心情統計 API（GET，需登入）
- `/meal-records/`：飲食紀錄頁，列出照片、估計熱量與每週統計（GET，需登入）
- `/meal-records/create/`：建立飲食紀錄 API（POST multipart，1~3 張照片各自送 AI 估算卡路里，需登入）
- `/meal-records/<id>/update/`：更新飲食紀錄欄位 API（POST，需登入）
- `/meal-records/<id>/delete/`：刪除飲食紀錄與照片 API（POST，需登入）
- `/meal-records/stats/`：每週消費金額與卡路里統計 API（GET，需登入）
- `/meal-photos/<id>/retake/`：更換單張照片並重新估算熱量 API（POST，需登入）
- `/gacha/status/`：扭蛋機狀態 API，回傳今日剩餘次數與可排除類別（GET，需登入）
- `/gacha/draw/`：扭蛋抽選 API，5 公里內排除指定類別與今日抽過的店後隨機抽一家，每日 3 次（POST，需登入）
- `/photo/`：Google Places 商家照片代理（GET，需登入，金鑰不落前端）
- `/favorites/`：使用者收藏餐廳清單（需登入）
- `/favorites/toggle/`：收藏/取消收藏餐廳 API（POST，需登入）
- `/register/`：使用者註冊
- `/login/`：使用者登入
- `/logout/`：使用者登出（POST）
- `/password-reset/`：輸入 Email 申請密碼重設驗證碼
- `/password-reset/verify/`：輸入 Email 收到的 6 位數驗證碼
- `/password-reset/confirm/`：驗證成功後設定新密碼
- `/password-reset/done/`：密碼重設完成，提供返回登入頁連結
- `/admin/`：Django Admin 後台

新增路由前要先確認：
- URL 名稱是否和功能一致
- 是否屬於目前允許的「心情選餐廳」範圍
- 是否需要登入或權限
- 是否需要更新 README

新增 URL 時，請在「目前擁有的路由」同步記錄，例如：

```text
/restaurants/<id>/：餐廳推薦詳細頁，顯示單一餐廳的評分、價位、菜系與推薦理由。
```

如果功能分支新增了路由，完成後通知整合者時也要說明新增了哪些 URL。

## 資料規則

- 餐廳推薦資料一律由 Google Places API 即時查詢，不從本機資料表讀取；舊的 `Restaurant`、`FoodCategory`、`Mood`、`UserMoodFoodPreference` 已移除。
- `FavoriteRestaurant`：使用者收藏的 Google Place snapshot，以 `user + place_id` 判斷是否已收藏。
- `MealFeedback`：使用者選定餐廳與星等評分，驅動高評分清單與「是否重複推薦」；取代舊的 History／returning-prompt（歡迎回來）流程。
- `DailyMoodRecord`：每位使用者每天一筆心情紀錄（`user + record_date` 唯一），供每週心情統計。
- `GachaDraw`：扭蛋機每日抽選紀錄，用於計算剩餘次數與排除已抽過的店。
- `MealRecord` + `MealPhoto`：使用者自建飲食紀錄，一筆掛 1~3 張餐點照片，照片經 OpenAI 影像辨識估算卡路里，檔案存於 `media/meal_photos/`（`MEDIA_ROOT`，不進 git）。
- `PasswordResetCode`：Email 驗證碼密碼重設。
- Profile 存於瀏覽器 `localStorage`，key 依登入的 `username` 區分（`dining-helper.profile.<username>`），不寫回後端資料庫；已有 Profile 時第二次進入首頁直接跳過設定步驟。

新增或修改資料表時記得補 migration，並通知組員由整合者協調套用到共用 Supabase。

## 開發檢查

提交前至少跑：

```bash
python manage.py check
```

有 model 變更時：

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py check
```

## 正式部署注意事項 (Production Deployment)

> [!IMPORTANT]
> 專案在推上正式/公開環境 (Production) 之前，**務必**執行以下安全與環境變數設定：

1. **抽離敏感金鑰 (SECRET_KEY)**
   - 預設在 `config/settings.py` 中的 `SECRET_KEY` 僅供本機開發使用。
   - 上線前，請在伺服器環境變數中設定真正的 `SECRET_KEY`，或使用 `.env` 檔案載入（並確認 `.env` 已加入 `.gitignore`）。
   - 絕不可將正式環境的金鑰提交至 GitHub 歷史紀錄中。

2. **關閉除錯模式 (DEBUG)**
   - 確保生產環境中的 `DEBUG` 被設為 `False`。
   - 調整 `ALLOWED_HOSTS`，僅允許正式環境的網域名稱（Domain Name）。

3. **靜態檔案收集**
   - 設定 `STATIC_ROOT` 並執行 `python manage.py collectstatic` 以整理網頁靜態檔案。
