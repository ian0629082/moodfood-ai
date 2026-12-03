# 環境變數矩陣

| 變數 | Production | 說明 |
|---|---|---|
| `DJANGO_ENV` | `production` | 啟用 production 安全預設並強制 DEBUG=False |
| `SECRET_KEY` | 必填 | 至少 50 字元的高熵隨機值，不可沿用 repo fallback |
| `ALLOWED_HOSTS` | 必填 | 逗號分隔正式 host，不包含 scheme |
| `CSRF_TRUSTED_ORIGINS` | 必填 | 完整 HTTPS origin，例如 `https://example.com` |
| `GOOGLE_PLACES_API_KEY` | 必填 | 只供後端 Text Search 與照片代理使用 |
| `OPENAI_API_KEY` | 必填 | 只供後端推薦文案與餐點照片卡路里估算使用 |
| `GOOGLE_PLACES_PHOTOS_ENABLED` | 預設 True | Google Cloud 專案未綁定帳單時 Places 不回傳照片；設 False 會在「沒有商家照片」處註明原因 |
| `DB_NAME`、`DB_USER`、`DB_HOST`、`DB_PORT` | 必填 | Supabase Session pooler 非敏感連線參數 |
| `DB_PASSWORD` | 必填 secret | Supabase database password，不可提交 Git |
| `DB_SSLMODE` | `require` | 強制資料庫連線使用 TLS |
| `SECURE_SSL_REDIRECT` | 預設 True | 若 TLS redirect 完全由可信 proxy 處理，可依架構調整 |
| `SESSION_COOKIE_SECURE` | 預設 True | 僅透過 HTTPS 傳送 session cookie |
| `CSRF_COOKIE_SECURE` | 預設 True | 僅透過 HTTPS 傳送 CSRF cookie |
| `USE_X_FORWARDED_PROTO` | 視平台 | 只有可信 reverse proxy 正確覆寫 header 時才啟用 |
| `SECURE_HSTS_SECONDS` | 分階段 | 先用 3600 驗證，再逐步提高；未確認 HTTPS 前維持 0 |
| `SECURE_HSTS_INCLUDE_SUBDOMAINS` | 視網域 | 所有子網域均永久支援 HTTPS 才可 True |
| `SECURE_HSTS_PRELOAD` | 視網域 | 完成 preload 條件並理解不可快速撤回後才可 True |
| `EMAIL_BACKEND` | 必填 | 正式 SMTP backend；不可使用 console backend |
| `DEFAULT_FROM_EMAIL` | 必填 | 正式寄件者地址 |
| `EMAIL_HOST*` | 視供應商 | SMTP host、port、user、password 與 TLS |

## Secret 規則

- 不將真實值寫入 `.env.example`、README、issue、PR、log 或前端。
- production 優先使用平台 secret manager 或 process environment。
- 金鑰輪替後必須重新啟動 application process。

GCP VM 範例使用 root 管理且權限為 `600` 的 `/etc/moodfood/moodfood.env`，內容可依 `deploy/gcp/moodfood.env.example` 建立。不要把實際環境檔放進專案目錄。
