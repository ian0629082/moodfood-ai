# 回滾與維運

## Rollback

1. 停止繼續發布新版本。
2. 保留錯誤 log、版本號與發生時間。
3. 回到上一個已驗證的 application artifact／commit。
4. 若 migration 不向後相容，依該 migration 的 rollback 計畫處理；不可直接在 Supabase Table／SQL Editor 手動改 schema。
5. 重新收集對應版本的 static files。
6. 執行 smoke test 後恢復流量。

## Backup

- 使用 Supabase 的備份／還原能力，並定期確認方案提供的保存範圍與還原流程。
- 備份需加密、限制權限並定期演練還原。
- 備份與還原演練需涵蓋 FavoriteRestaurant、MealFeedback、DailyMoodRecord、MealRecord 與 password reset 資料。

## Monitoring

至少監控：

- HTTP 5xx、登入失敗率與 CSRF 錯誤。
- `/recommend/` 延遲、rate limit、Places 與 OpenAI 失敗率。
- SMTP 寄送失敗與 password reset 異常。
- 磁碟空間、SQLite 鎖定／損毀與備份結果。
- 靜態檔案 404 與圖片代理錯誤。

Log 不得記錄 API key、密碼、完整 session、CSRF token 或完整推薦 payload 中不必要的個人資料。

## Incident checklist

- 記錄開始時間、影響範圍、版本與環境。
- 優先停止資料外洩與持續錯誤，再進行根因分析。
- 若 secret 疑似外洩，立即撤銷與輪替，不能只刪除 Git 最新版本。
- 事件結束後補上測試、runbook 與預防措施。
