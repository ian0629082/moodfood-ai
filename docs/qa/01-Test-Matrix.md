# 自動化與流程測試矩陣

| 區域 | 主要驗證 | 自動化／人工 |
|---|---|---|
| Authentication | 首頁與會員功能需登入、登出使用 POST | Django tests |
| Home | 四時段圖片、定位入口、底部導覽與必要 scripts 存在 | HomeViewTests |
| Location | 未授權時顯示錯誤；按開始推薦可直接觸發定位 | Manual browser |
| Profile | age 1–100、飲食互斥、過敏提示、username localStorage | Manual browser |
| Query | mood 與 motivation 必選；價位與距離保留預設值 | Manual browser |
| Recommend | payload、rate limit、Places/OpenAI 失敗處理 | Django tests |
| Results | 首輪、換一批、放寬搜尋、選擇紀錄 | Django tests + manual |
| Favorites | user + place_id toggle 與使用者隔離 | Django tests |
| Feedback | pending、星等、封鎖與高評分紀錄 | Django tests |
| Password reset | 驗證碼、逾時、重送與 generic response | Django tests |

## 必跑指令

```powershell
python manage.py check
python manage.py test
git diff --check
git status --short
```

