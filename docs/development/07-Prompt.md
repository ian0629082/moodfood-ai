# Implementation Prompt Guide

本文件提供交給 AI 或開發者的工作模板。Prompt 應限制範圍、指定真實來源與驗收方式，不要求「照圖片整站重寫」。

## Required Context

每個實作 Prompt 至少包含：

1. 先讀根目錄 `README.md`、`AGENTS.md` 與相關程式碼。
2. 指定要遵循的 Foundation、Component、Screen 文件。
3. 說明現行技術是 Django Template、CSS、原生 JavaScript。
4. 列出可修改與不可修改的檔案／行為。
5. 明確禁止新增拍照、食物辨識、日記、Routes 或 Geocoding API。
6. 要求保留 CSRF、登入、URL reverse、selector 與 API payload。
7. 要求執行可重現的檢查。

## Feature Prompt Template

```text
請在 Food Recommendation 專案的 feature 分支完成：<單一目標>。

開始前：
- 讀 README.md、AGENTS.md。
- 讀 docs/design-system/<相關文件>。
- 讀 docs/components/<相關元件>。
- 讀 docs/screens/<相關畫面>。
- 讀目前 Template、CSS、JS、URL、view 與測試。

範圍：
- 可修改：<明確檔案或區域>。
- 不修改：route、model、migration、外部 API 契約，除非本需求逐項列出。
- 保留既有 id、data-*、CSRF、Django {% url %} 與 localStorage username 隔離。
- 不新增拍照／辨識／日記；不呼叫 Routes／Geocoding；secret 不進前端。

UI：
- 使用既有 design token。
- 實作 default、hover、active、focus、disabled、loading、empty、error。
- 支援鍵盤、200% zoom 與 prefers-reduced-motion。

完成後：
- 執行 python manage.py check。
- 執行相關 Django tests 與 git diff --check。
- 回報變更檔案、測試、route、migration、package 與已知限制。
```

## Component Prompt Example

```text
請依 docs/components/Button.md 統一首頁主要與次要按鈕樣式。
只修改 Template class 與 CSS；不要更改按鈕 id、type、data-*、事件或文字流程。
色彩引用 docs/design-system/02-Color-System.md，尺寸引用 04-Spacing.md。
驗證定位前 disabled、定位中 loading、focus-visible、手機 320px 與 reduced motion。
```

## API Prompt Example

```text
請改善 /recommend/ 的前端錯誤呈現，不改 API payload 或 view。
先核對 recommendations/views.py、urls.py、live_recommend.js 與
docs/development/06-API-Integration.md。
400 顯示可修正訊息、429 保留後端訊息、500 保留輸入並提供重試；
不得將 request、座標、Profile 或內部錯誤輸出到 console。
```

## Review Prompt Template

```text
只做 review，不直接修改。
優先檢查：
1. 是否破壞 Django route、CSRF、session 或 selector 契約。
2. 是否有 XSS、secret、位置與個資暴露。
3. 是否偏離 Foundation／Component／Screen 規範。
4. 是否缺 loading、empty、error、keyboard、focus、reduced motion。
5. 是否新增被排除的產品範圍或付費 API。

依嚴重度列 findings，附檔案與行號；若無問題，說明剩餘測試風險。
```

## Anti-patterns

- 「幫我變漂亮」：沒有成功條件或規範來源。
- 「改成 Next.js＋Tailwind＋shadcn」：一次改變架構、build、UI 與資料流。
- 「完全照圖」：忽略 responsive、狀態、文案、可及性與真實資料。
- 「可以自由重構」：範圍無上限，容易破壞既有 selector 與 API。
- 把範例 path／payload 當需求：先以現有程式碼確認，不虛構 `/api/mood`。

