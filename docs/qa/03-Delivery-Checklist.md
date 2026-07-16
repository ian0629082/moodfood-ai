# 交付清單

## Git

- [ ] 功能分支不是 `main`。
- [ ] `.env`、`db.sqlite3`、`.venv/`、log 與快取未被追蹤。
- [ ] 新增的四張時段圖片、CSS、JS、模板、測試與文件全部列入提交。
- [ ] `git diff --check` 通過。

## Django

- [ ] `python manage.py check` 通過。
- [ ] `python manage.py test` 通過。
- [ ] 無 model 或 migration 變更；若有，通知所有組員執行 migrate。
- [ ] 無新增套件；若有，更新 requirements.txt 並說明用途。
- [ ] 無新增 URL；若有，同步更新 README。

## Secrets 與外部服務

- [ ] OpenAI 與 Google Places key 只存在後端環境。
- [ ] 前端原始碼、HTML、console 與錯誤內容不包含 key。
- [ ] Google Places 僅使用 Text Search 與照片代理。
- [ ] 導航連結只組合 Google Maps URL，不呼叫 Routes 或 Geocoding API。

## 通知整合者

交付訊息需包含分支名稱、完成內容、migration、套件、URL 變更、測試方式與已知限制。

