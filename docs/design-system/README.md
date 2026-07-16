# MoodFood AI Design Foundation

本目錄是 MoodFood AI 的設計基礎與單一規範來源。它先定義品牌、視覺與互動規則，再由 `docs/components/` 和 `docs/screens/` 引用；任何畫面不應自行創造新的顏色、字級、間距或動畫。

## 產品範圍

目前只涵蓋「心情選餐廳」：定位、個人偏好、心情與用餐需求、餐廳推薦、收藏、用餐評分及每週心情。拍照、食物辨識、食物日記及相關畫面不在本階段範圍。

目前實作平台是 Django Template、原生 JavaScript 與 CSS。Tailwind、shadcn/ui、React、Next.js 和 Framer Motion 僅能在後續 Developer Guide 作為 token 映射，不是目前的技術前提。

## 文件索引

1. [Design Principles](01-Design-Principles.md)
2. [Color System](02-Color-System.md)
3. [Typography](03-Typography.md)
4. [Spacing](04-Spacing.md)
5. [Icons](05-Icons.md)
6. [Motion](06-Motion.md)
7. [Accessibility](07-Accessibility.md)

## Token 命名

設計稿、CSS 與未來的 Figma Variables 使用相同語意：

```text
primitive: color.primary.700
semantic:  color.action.primary
component: button.primary.background
```

- Primitive token 描述固定數值，不描述用途。
- Semantic token 描述用途，不綁定單一元件。
- Component token 只在元件確有例外時建立。
- 畫面文件只能引用 token，不直接新增 hex、像素或陰影。

## 變更流程

1. 先確認現有 token 是否能表達需求。
2. 無法表達時，先修改 Foundation 並記錄理由。
3. 檢查一般、hover、active、focus、disabled 與錯誤狀態。
4. 檢查鍵盤、縮放、對比及 reduced motion。
5. 再同步到 Component、Screen 與程式碼。

Foundation 版本採 Git 歷史管理。破壞既有語意的 token 更名，必須連同所有引用處一起修改。
