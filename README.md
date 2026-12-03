# Food Recommendation（MoodFood AI）

以「心情」為核心的餐廳推薦與飲食紀錄 Web App。Django + Supabase PostgreSQL，單頁工作台風格 UI，結合 Google Places 即時餐廳資料與 OpenAI 文案／影像辨識。

🚀 **Live Demo**：<https://moodfood-ai.onrender.com/>

> 部署於 Render 免費方案，閒置一段時間後首次開啟需等待約 30～60 秒喚醒。

## 專案範圍

已開放開發（皆需登入）：

- **心情選餐廳**（首頁 `/`）：定位 → 心情／動機／價位／距離 → 透過 Google Places API (New) 抓即時餐廳資料，並由 OpenAI 生成推薦文案（3 間餐廳），支援未選中時的次輪放寬推薦
- **命運扭蛋機**：懶得選時，5 公里內排除指定類別後隨機抽一家，每日 3 抽（跨裝置一致）
- **餐廳收藏**：把喜歡的 Google Place 收進 `/favorites/` 清單
- **用餐回饋星等**：選了餐廳後以星等評分，作為「是否重複推薦」與高評分清單的依據
- **高評分餐廳**（`/high-ratings/`）：彙整自己給過高星評價的餐廳
- **每週心情**（`/moods/weekly/`）：每日心情紀錄，產出圓餅圖、七天時間軸與 AI 心情提醒
- **飲食紀錄 + AI 卡路里**（`/meal-records/`）：自行拍照上傳餐點（每筆 1~3 張），交由 OpenAI 影像辨識估算熱量，並記錄餐廳／食物／金額／日期與每週消費、熱量統計
- **會員系統**：註冊、登入、登出、Email 驗證碼密碼重設

> 「拍照記錄食物／卡路里」原本列為暫不實作，團隊已在 `feature/diet-record`（commit `1d844ae`）解除限制並改版為「飲食紀錄」，現為正式功能。

Places API 使用範圍（2026-07-07 團隊已同意解除原本的全面禁用）：

- 只允許 `places:searchText`（Text Search）與商家照片端點，金鑰只存在後端 `.env`，前端從不直接呼叫 Google
- 仍然**不可**新增 Routes API、Geocoding API 或其他付費地圖/定位 API
- 餐廳導航連結用 `https://www.google.com/maps/dir/...` 純組字串產生，不呼叫任何地圖 API

舊版「手動填 `latitude`/`longitude` + 卡片內嵌地圖」的做法已移除；首頁不再使用本機 `Restaurant`、`FoodCategory`、`Mood` 或 `UserMoodFoodPreference` 資料表。

## 主要功能與流程

每個畫面的資訊架構、狀態與驗收條件另有設計文件，詳見 [`docs/screens/`](docs/screens/README.md)。行動版底部導覽的視覺樣稿見 [`docs/mockups/bottom-nav-preview.png`](docs/mockups/bottom-nav-preview.png)。

### 心情選餐廳（首頁 `/`）

```text
取得定位 → 首次填會員資料（心情/動機/價位/距離） → 即時推薦 3 間餐廳
   → 收藏 / 選擇 / 導航 / 換一批 → 結果不足時放寬搜尋（次輪推薦）
```

- 定位與偏好在同一頁完成，Profile 存在瀏覽器 `localStorage`（key 依 `username` 區分），第二次進站直接跳過設定。
- 選定餐廳後 CTA 轉為 Google Maps 導航連結（純組字串，不呼叫地圖 API）。
- 畫面拆解：[Home](docs/screens/01-Home.md)、[Profile Setup](docs/screens/02-ProfileSetup.md)、[Mood and Needs](docs/screens/03-MoodAndNeeds.md)、[Results](docs/screens/04-Results.md)。

### 命運扭蛋機

首頁「取得位置」卡片旁的入口，5 公里內排除勾選的類別與今日抽過的店後隨機抽一家；每日上限 3 次，抽選紀錄存在後端（`GachaDraw`）以跨裝置一致。

### 飲食紀錄 + AI 卡路里（`/meal-records/`）

```text
新增紀錄（餐廳/食物/金額/日期） → 上傳 1~3 張餐點照片
   → 每張送 OpenAI 影像辨識估算熱量 → 頁面彙整每週消費金額與卡路里
```

照片上傳存於 `media/meal_photos/`，可單張重拍重新估算。可從推薦結果帶 `?restaurant=店名` 預填新增表單。

### 用餐回饋與每週心情

- 選定餐廳後以星等回饋（`MealFeedback`），驅動 [High Ratings](docs/screens/06-HighRatings.md) 高評分清單與「是否重複推薦」判斷，取代舊的「歡迎回來」流程。
- 每日心情紀錄彙整成 [Weekly Mood](docs/screens/07-WeeklyMood.md)：圓餅圖、七天時間軸與 AI 心情提醒。

### 會員系統

註冊 / 登入 / 登出，以及四步驟 Email 驗證碼密碼重設（詳見下方「密碼重設與 Email 設定」）。畫面拆解：[Login](docs/screens/08-Login.md)、[Register](docs/screens/09-Register.md)、[Password Reset](docs/screens/10-PasswordReset.md)。

## 技術規格

- Python 3.14
- Django 6.0
- Supabase PostgreSQL（所有組員共用同一個開發資料庫）
- OpenAI（`openai` 套件）：推薦文案與餐點照片卡路里估算
- Pillow：處理飲食紀錄上傳的餐點照片
- 上傳檔案存於 `media/`（`MEDIA_ROOT`，不進 git）
- 主要 app：`recommendations`
- 專案設定：`config`
- 文字檔統一使用 UTF-8

## 環境變數 (.env) 說明

專案使用 `python-dotenv` 讀取本機環境變數。`.env` 包含敏感設定與個人開發配置，不會推上 git。

組員第一次 clone / pull 專案後，需要複製 `.env.example` 建立自己的本機 `.env`：

```bash
# Windows PowerShell
Copy-Item .env.example .env

# macOS / Linux
cp .env.example .env
```

可依據需求在 `.env` 中修改 `SECRET_KEY`、`DEBUG` 與 `ALLOWED_HOSTS` 等設定。

資料庫使用 Supabase 的 Session pooler（port `5432`）。請自行建立 Supabase 專案，在 **Connect → Direct → Session pooler** 取得連線字串並拆到下列欄位；`DB_PASSWORD` 不能提交到 Git：

```text
DB_NAME=postgres
DB_USER=postgres.your-project-ref
DB_PASSWORD=your-supabase-database-password-here
DB_HOST=aws-1-ap-northeast-1.pooler.supabase.com
DB_PORT=5432
DB_SSLMODE=require
```

心情選餐廳的即時推薦功能需要另外在 `.env` 填入 `GOOGLE_PLACES_API_KEY`、`OPENAI_API_KEY`（跟組員要或自己申請）。沒有填的話，`/` 首頁的推薦功能會回傳錯誤訊息，但不影響登入/註冊等其他既有功能。

## Supabase 共用資料庫說明

所有組員的 Django 都連到同一個 Supabase PostgreSQL 開發資料庫，因此帳號、收藏、回饋、心情與飲食紀錄資料會跨裝置共用。使用者上傳的照片仍存在各自電腦的 `media/`，不會因資料庫共用而自動同步。

資料表結構仍只使用 Django migrations 管理，不使用 Supabase SQL Editor 或 Table Editor 手動修改 schema。新增、修改或刪除 migration 檔案時，必須立即通知所有組員，並由一位整合者協調執行：

```bash
python manage.py migrate
```

不要多人同時對共用資料庫執行 migration。通知內容至少包含：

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

啟動後開啟：

```text
http://127.0.0.1:8000/
```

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
git commit -m "feat: describe your change
```

5. 完成功能後推上遠端：

```bash
git commit -m "feat: 完成功能說明" 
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

目前擁有的路由：

- `/service-worker.js`：PWA service worker（公開技術路由，僅負責安裝與更新，不快取使用者資料）
- `/`：心情選餐廳首頁，定位→會員資料→心情/動機/價位/距離→即時推薦結果（需登入）
- `/recommend/`：即時推薦 API（POST），處理首輪與「換一批」（需登入）
- `/recommend/widen/`：保底不足時的「放寬搜尋」補足 API（POST，需登入）
- `/recommend/select/`：記錄使用者從推薦中選定的餐廳，建立待評分回饋 API（POST，需登入）
- `/feedback/pending/`：查詢尚未評分的用餐回饋清單 API（GET，需登入）
- `/feedback/rate/`：為指定用餐回饋送出星等評分 API（POST，需登入）
- `/high-ratings/`：高評分餐廳頁，彙整自己給過高星評價的餐廳（GET，需登入）
- `/moods/weekly/`：每週心情圓餅圖、七天時間軸與 AI 心情提醒（GET，需登入）
- `/api/moods/weekly/`：指定日期所在週的個人心情統計 API（GET，需登入，可使用 `?date=YYYY-MM-DD`）
- `/photo/`：Google Places 商家照片代理（GET，需登入，金鑰不落前端）
- `/favorites/`：使用者收藏餐廳清單（需登入）
- `/favorites/toggle/`：收藏/取消收藏餐廳 API（POST，需登入）
- `/meal-records/`：飲食紀錄頁，列出照片、估計熱量、餐廳/食物/金額/日期與每週統計（GET，需登入，可用 `?restaurant=店名` 預填新增表單）
- `/meal-records/create/`：建立飲食紀錄 API（POST multipart，1~3 張照片各自送 AI 估算卡路里，需登入）
- `/meal-records/<id>/update/`：更新飲食紀錄欄位 API（POST JSON，需登入）
- `/meal-records/<id>/delete/`：刪除飲食紀錄與照片檔案 API（POST，需登入）
- `/meal-records/stats/`：每週（週一～週日）消費金額與卡路里統計 API（GET，需登入，可用 `?offset=-N` 查前 N 週）
- `/meal-photos/<id>/retake/`：更換飲食紀錄中的單張照片並重新估算熱量 API（POST，需登入）
- `/gacha/status/`：扭蛋機狀態 API，回傳今日剩餘次數與可排除的類別選項（GET，需登入）
- `/gacha/draw/`：扭蛋抽選 API，5 公里內排除指定類別與今日抽過的店後隨機抽一家，每日限 3 次（POST，需登入）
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

## 密碼重設與 Email 設定

密碼重設流程共有四步：

```text
忘記密碼 → 輸入 Email → 輸入 6 位數驗證碼 → 設定新密碼 → 返回登入
```

本機開發預設使用 Django console email backend，驗證碼會顯示在開發 server 的終端機輸出中，不會真的寄到外部信箱。

如果要改用 SMTP，請使用環境變數設定：

```text
EMAIL_BACKEND
DEFAULT_FROM_EMAIL
EMAIL_HOST
EMAIL_PORT
EMAIL_HOST_USER
EMAIL_HOST_PASSWORD
EMAIL_USE_TLS
```

注意：

- 不要把 Email 密碼、Gmail App Password、SMTP token 或任何寄信憑證提交到 Git。
- 不要把 `.env` 加進 Git。
- 此功能新增 `recommendations/migrations/0004_passwordresetcode.py`；若共用 Supabase 尚未套用，請由整合者協調執行 migration。
- 修改後至少執行 `python manage.py check` 與 `python manage.py test recommendations`。

## 資料規則

目前餐廳推薦主線資料規則：

- 餐廳推薦資料一律由 Google Places API 即時查詢，不從本機資料表讀取。
- 舊的 `Restaurant`、`FoodCategory`、`Mood`、`UserMoodFoodPreference` 已移除；會員註冊不再設定「心情對應食物分類」。
- `FavoriteRestaurant` 只保存使用者收藏的 Google Place snapshot，以 `user + place_id` 判斷是否已收藏。
- `MealFeedback` 記錄使用者選定的餐廳與星等評分，驅動高評分清單與「是否重複推薦」；取代舊的 History／returning-prompt（歡迎回來）流程。
- `DailyMoodRecord` 每位使用者每天一筆心情紀錄，供每週心情統計使用（`user + record_date` 唯一）。
- `GachaDraw` 記錄扭蛋機每日抽選，用於計算剩餘次數與排除已抽過的店。
- `MealRecord` + `MealPhoto` 是使用者自建的飲食紀錄：一筆紀錄掛 1~3 張餐點照片，照片經 OpenAI 影像辨識估算卡路里，檔案存於 `media/meal_photos/`。
- Profile 存於瀏覽器 `localStorage`，key 依登入的 `username` 區分（`dining-helper.profile.<username>`），不寫回後端資料庫；已有 Profile 時第二次進入首頁直接跳過設定步驟。

目前的資料表（`recommendations` app models）：

- `FavoriteRestaurant`、`MealFeedback`、`PasswordResetCode`、`DailyMoodRecord`、`GachaDraw`、`MealRecord`、`MealPhoto`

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
