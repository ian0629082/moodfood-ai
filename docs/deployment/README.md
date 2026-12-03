# 第七冊：正式部署與維運

第七冊提供 MoodFood AI 的 production deployment、rollback 與 operations runbook。文件不綁定特定雲端平台，也不會直接建立外部資源；正式網域、主機、資料庫與郵件供應商需由團隊決定。

## 上線流程

1. 準備 production 環境變數與 secrets。
2. 安裝 `requirements-production.txt`。
3. 執行 `python manage.py migrate`。
4. 執行 `python manage.py collectstatic --noinput`。
5. 執行 `python manage.py check --deploy`。
6. 以 production WSGI/ASGI server 啟動，不使用 `runserver`。
7. 驗證登入、定位、推薦、收藏、回饋與密碼重設。
8. 啟用健康監控、錯誤紀錄與備份。

## 文件

- [環境變數矩陣](01-Environment.md)
- [部署 Runbook](02-Runbook.md)
- [回滾與維運](03-Rollback-Operations.md)
- [Render 免費方案部署（面試示範用）](04-Render.md)

## 目前狀態

- 已設定 `STATIC_ROOT`。
- `DJANGO_ENV=production` 時會關閉 DEBUG，並預設啟用 HTTPS redirect、secure session cookie 與 secure CSRF cookie。
- production process environment 會優先於 `.env`，避免部署平台注入的 secrets 被舊檔案覆蓋。
- HSTS 秒數、subdomains 與 preload 仍需部署者明確設定。
- 資料庫使用 Supabase PostgreSQL Session pooler；連線密碼僅放在部署環境的 secret／environment file。
- 示範部署使用 Render 免費方案，設定檔為根目錄的 `render.yaml`，靜態檔由 WhiteNoise 提供。
- GCP VM 的範例設定（參考用）位於 `deploy/gcp/`，MoodFood 使用 `127.0.0.1:8001`，不影響既有的 8000 服務。
