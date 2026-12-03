# Render 免費方案部署（面試示範用）

本文件說明如何把 MoodFood AI 部署到 [Render](https://render.com) 免費方案，作為作品集／面試現場示範使用。設定檔為專案根目錄的 `render.yaml`（Render Blueprint）。

## 架構與限制

| 項目 | 作法 |
|---|---|
| 網站主機 | Render Free Web Service（Python、Singapore 區域） |
| 資料庫 | 自己的 Supabase PostgreSQL（Session pooler） |
| 靜態檔 | `collectstatic` 後由 WhiteNoise 直接提供，不需要 Nginx |
| 上傳照片 | `SERVE_MEDIA=True` 由 Django 提供；**服務重啟或重新部署後檔案會消失** |
| 啟動方式 | Gunicorn（2 workers，timeout 120 秒，給 OpenAI 估算卡路里足夠時間） |

免費方案的限制：

- **閒置 15 分鐘會休眠**，下次開啟需等待約 30～60 秒。面試前請先自行打開網址喚醒，或用 [cron-job.org](https://cron-job.org) 每 10 分鐘連一次 `https://<你的服務>.onrender.com/login/` 保持喚醒。
- 飲食紀錄的照片不保存：重啟後紀錄仍在資料庫，但照片會顯示「示範環境不保存照片，伺服器重啟後已清除」。
- 免費方案的流量與額度可能調整，部署前請以 Render 價格頁為準。

## 事前準備

1. 程式碼已推到自己的 GitHub repo（Render 從 `main` 分支部署）。
2. 自己的 Supabase 專案，已取得 Session pooler 的 `DB_USER`、`DB_HOST` 與資料庫密碼。
3. 自己申請的 `GOOGLE_PLACES_API_KEY`（Places API (New)）與 `OPENAI_API_KEY`，並在各自後台設定用量上限或預算警示。

## 部署步驟

1. 登入 Render，點 **New → Blueprint**。
2. 連結 GitHub，選擇這個 repo。Render 會讀取 `render.yaml`，建立名為 `moodfood-ai` 的 Web Service。
3. 依畫面要求填入 `sync: false` 的變數：

   | 變數 | 填什麼 |
   |---|---|
   | `DB_USER` | Supabase Session pooler 的 user，例如 `postgres.xxxxxxxx` |
   | `DB_PASSWORD` | Supabase 資料庫密碼 |
   | `DB_HOST` | Session pooler host，例如 `aws-1-ap-northeast-1.pooler.supabase.com` |
   | `GOOGLE_PLACES_API_KEY` | 自己的 Places API (New) 金鑰 |
   | `OPENAI_API_KEY` | 自己的 OpenAI 金鑰 |

   `SECRET_KEY` 由 Render 自動產生；`ALLOWED_HOSTS` 與 `CSRF_TRUSTED_ORIGINS` 會自動加入 Render 提供的 `*.onrender.com` 網址，不用手動設定。
4. 按 **Apply**。建置流程會依序執行：安裝套件 → `collectstatic` → `migrate` → 用 Gunicorn 啟動。
5. 部署完成後打開 `https://<服務名稱>.onrender.com/`，應該會導向登入頁。

之後每次 push 到 GitHub 的 `main`，Render 會自動重新部署。

## 部署後檢查

- 註冊 → 登入 → 首頁定位 → 選心情 → 推薦餐廳。
- 扭蛋機可以抽出餐廳。
- 飲食紀錄可以上傳照片並估算卡路里，當下照片能正常顯示。
- 收藏、心情、紀錄頁底部內容沒有被導覽列蓋住。

## 選用設定

| 變數 | 說明 |
|---|---|
| `GOOGLE_PLACES_PHOTOS_ENABLED` | `render.yaml` 預設為 `False`（Google Cloud 專案未綁定帳單時不會回傳商家照片，畫面會註明原因）。綁定帳單後改為 `True`。 |
| `EMAIL_BACKEND`、`EMAIL_HOST*`、`DEFAULT_FROM_EMAIL` | 忘記密碼的驗證碼信件。未設定時只會印在 Render log，不會真的寄出；需要時可設定 Gmail SMTP（應用程式密碼）。 |
| 自訂網域 | 在 Render 服務的 **Settings → Custom Domains** 加入，並把網域加進 `ALLOWED_HOSTS` 與 `CSRF_TRUSTED_ORIGINS`（`https://` 開頭）。 |

## 常見問題

- **建置失敗 `Missing required environment variable: DB_...`**：Render 後台的 Environment 少填了資料庫變數。
- **打開網站一直轉圈**：服務正在從休眠中喚醒，等 30～60 秒。
- **推薦時出現 Places API 錯誤**：確認金鑰的 API 限制有勾選 Places API (New)，且「應用程式限制」為「無」（請求從 Render 伺服器發出，不是瀏覽器）。
