# React and Next.js Migration

現行首頁不是 React App。若產品日後確認遷移，應採漸進式路線，先隔離可重用 UI 與 API client，再決定是否需要 Next.js；不可在同一 PR 重寫完整推薦流程。以下邊界依 [Next.js Server and Client Components](https://nextjs.org/docs/app/getting-started/server-and-client-components) 核對，本頁最後核對日期為 2026-07-15。

## Proposed Boundaries

```text
app/
├── page.tsx
├── favorites/page.tsx
├── high-ratings/page.tsx
└── moods/weekly/page.tsx
components/
├── ui/                  shadcn primitives + MoodFood tokens
├── recommendation/      query、result、restaurant card
├── feedback/            pending rating
└── mood/                selector、timeline、pie chart
lib/
├── api/                  typed Django API client
├── profile-storage.ts    username-scoped localStorage
└── types.ts
```

這只是未來結構，不代表要新增同名 route。Django 仍可保留 authentication、資料庫與 API；Next.js 不得直接持有 Google Places／OpenAI key。

## State Ownership

| State | Owner | Persistence |
|---|---|---|
| Authenticated user | Django session | secure cookie |
| CSRF | Django | cookie／server-rendered token |
| Location | page flow | memory only |
| Profile | profile store | `dining-helper.profile.<username>` |
| Query and rounds | recommendation flow | memory only |
| Favorites / feedback / mood | Django | database |

不要把整個流程放入單一 Context。Server state、browser preference 與短暫 UI state 分開管理；只有多個遠端畫面需要 cache 時再評估資料 fetching library。

## Example Component API

```tsx
type MoodOption = "stressed" | "sad" | "happy" | "tired" | "angry" | "bored";

type MoodSelectorProps = {
  value: MoodOption | null;
  onChange: (value: MoodOption) => void;
  disabled?: boolean;
};

export function MoodSelector({ value, onChange, disabled }: MoodSelectorProps) {
  return <fieldset disabled={disabled}>{/* radio options */}</fieldset>;
}
```

元件 props 使用產品語意，不傳入一串只能在某畫面理解的 CSS flags。Restaurant Card 的收藏與選餐 action 由上層注入，Card 不自行讀全域 state。

## Rendering Guidance

- 需要登入且高度互動的推薦工作台可採 client component；不要為使用 hooks 把整棵樹都標成 client。
- 靜態標題、導覽與 server-fetched 清單優先留在 server boundary。
- 存取 `window`、geolocation、localStorage 必須在 client lifecycle 內。
- 不在 browser bundle 放任何 server secret。
- Django session 跨 origin 時需要明確處理 cookie、CSRF、CORS 與 trusted origins；優先同源部署。

## Migration Sequence

1. 為現有 Django API 補齊契約測試。
2. 抽出 Design Token 與無行為 UI primitives。
3. 建立 typed API client，與現有 vanilla client 對照測試。
4. 先遷移獨立頁面，再遷移首頁四階段狀態機。
5. 驗證登入、CSRF、429、錯誤、定位拒絕與 localStorage 隔離。
6. 完整 parity 後才移除舊 Template／JS。
