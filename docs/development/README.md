# MoodFood AI Developer Guide

第四冊把前三冊的設計規範轉成可維護的前端實作方式。現行產品使用 **Django Template、原生 JavaScript 與 CSS**；Tailwind CSS、shadcn/ui、React、Next.js 與 Framer Motion 是未來遷移對照，不是目前安裝完成的依賴。

## 閱讀順序

1. [Current Stack](01-Current-Stack.md)：現行架構、檔案責任與變更流程
2. [Tailwind](02-Tailwind.md)：Design Token 到 Tailwind 的映射
3. [shadcn/ui](03-Shadcn.md)：元件庫映射與可及性責任
4. [React and Next.js](04-React-Nextjs.md)：未來元件邊界與遷移順序
5. [Framer Motion](05-Framer-Motion.md)：Motion Token 與 reduced motion
6. [API Integration](06-API-Integration.md)：目前 Django API 契約與錯誤處理
7. [Prompt Guide](07-Prompt.md)：交付 AI／開發者的安全實作 Prompt

## 規範優先序

```text
Design Foundation
      ↓
Component Library
      ↓
Screen Design
      ↓
Developer Guide
      ↓
Production code
```

發生衝突時，以目前可執行的 Django 路由、view 與資料模型為真實資料契約；視覺決策以 `docs/design-system/` 為準。不可為了套用範例而虛構 route、API、資料表或產品流程。

## Definition of Done

- 沒有破壞 Template 中既有的 `id`、`name`、`data-*`、URL 或 CSRF 契約。
- 使用 Foundation token，不在 Screen 或元件任意新增顏色與間距。
- Keyboard、focus、loading、empty、error 與 reduced-motion 狀態可用。
- 沒有把 API key、Secret Key、帳密或精確位置寫入前端、Git 或 log。
- 行為修改至少通過 `python manage.py check` 與相關測試。
- 新 route 同步更新 README；model 變更使用 migration 並通知團隊。

## 明確不做

- 不因本指南直接安裝 Node、Tailwind、React、Next.js、shadcn/ui 或 Framer Motion。
- 不建立拍照、食物辨識、食物日記、History 或虛構的 `/api/mood`。
- 不讓瀏覽器直接呼叫 Google Places 或 OpenAI；金鑰與外部服務只留在後端。

