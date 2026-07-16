# Current Stack

## 現行技術

| Layer | Technology | Responsibility |
|---|---|---|
| Server | Django 6 | Authentication、Template、API、CSRF、資料驗證 |
| Data | SQLite | 本機開發資料；schema 由 migration 管理 |
| View | Django Template | 可存取的 HTML 結構與後端 URL 注入 |
| UI | CSS | token、layout、responsive、component state |
| Interaction | Vanilla JavaScript | 單頁工作台狀態、定位、fetch、動態 Card |
| External data | Google Places API (New) | 僅後端 Text Search 與商家照片代理 |
| Recommendation copy | OpenAI | 僅後端產生推薦文字 |

## 主要檔案責任

```text
recommendations/
├── urls.py                         route 名稱與 path
├── views.py                        權限、驗證、JSON response
├── models.py                       收藏、回饋、每日心情
└── services/                       Places、LLM、推薦與偏好邏輯
templates/recommendations/
├── base.html                       全站 shell
└── home.html                       首頁四階段 HTML 與 URL data attributes
static/recommendations/
├── styles.css                      現有全站樣式
├── live_recommend.js               首頁流程與 API client
└── weekly_moods.js                 每週心情圖表
```

Template 負責提供正確語意與 server-generated URL；JavaScript 不硬編 path。首頁以 script 的 `data-recommend-url` 等屬性取得 `{% url %}` 結果，並從隱藏 CSRF form 讀 token。

## UI State

首頁狀態分為 `home → profile → query → results`。Profile 使用依 username 隔離的 localStorage key：

```text
dining-helper.profile.<username>
```

只保存 age、gender、healthGoal、dietaryRestrictions、spicyLevel 與 excludedPlaceIds。不要保存 CSRF、API key、密碼或不必要的精確位置；定位只存在當次頁面記憶體。

## 安全 DOM 規則

- 靜態結構優先放 Template，動態清單才由 JS 建立。
- 使用 `textContent` 或既有 `escapeHtml` 處理外部文字；不得直接把 Places／LLM 回傳拼入未轉義 HTML。
- `id`、`data-value` 與 script `data-*-url` 視為前後端契約，改名必須同步 Template、JS 與測試。
- 表單控制項保留 label、name、button type 與 focus 順序。
- disabled 不取代 loading／error 說明；非同步完成後用 `finally` 恢復控制項。

## 建議開發流程

1. 從最新 `main` 建立 feature／fix／docs 分支。
2. 先讀相關 Screen、Component 與 Foundation 文件。
3. 列出會受影響的 route、Template selector、payload 與狀態。
4. 小範圍修改，避免同時重構 UI 與後端契約。
5. 測試 happy path、拒絕定位、無結果、429、500、重試與鍵盤操作。
6. 執行：

```powershell
python manage.py check
python manage.py test recommendations
git diff --check
git status --short
```

若只有文件變更，不需要 migration，也不可順手格式化無關程式碼。

