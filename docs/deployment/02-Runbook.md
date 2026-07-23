# 部署 Runbook

## Preflight

```powershell
python -m pip install -r requirements-production.txt
python manage.py check
python manage.py test
python manage.py check --deploy
```

確認 `DJANGO_ENV=production`、正式 `SECRET_KEY`、host、CSRF origins、Places/OpenAI keys 與 SMTP 均由 production environment 提供。

## Database

部署前先確認 Supabase 備份與團隊 migration 協調，再執行：

```powershell
python manage.py migrate --plan
python manage.py migrate
```

目前功能分支沒有 migration 變更，但每次部署仍需檢查 migration plan。

## Static files

```powershell
python manage.py collectstatic --noinput
```

`STATIC_ROOT` 為專案根目錄的 `staticfiles/`；該輸出應由 web server、CDN 或平台 static service 提供，不提交 Git。

## Start

正式環境不可使用 `python manage.py runserver`。GCP VM 使用 Gunicorn systemd service；範例位於 `deploy/gcp/moodfood.service`，僅監聽 `127.0.0.1:8001`，由 Nginx 對外提供服務。

## Smoke test

- 未登入 `/` 會導向登入頁。
- 登入、登出與密碼重設正常。
- 定位拒絕時顯示錯誤，允許後可進入 Profile／條件畫面。
- `/recommend/` 能回傳推薦或清楚的外部服務錯誤。
- 收藏、待評分、星等與高評分頁正常。
- `/photo/` 不會將 Places key 暴露給前端。
