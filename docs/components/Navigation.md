# Navigation

參照：[Typography](../design-system/03-Typography.md) · [Spacing](../design-system/04-Spacing.md) · [Accessibility](../design-system/07-Accessibility.md)

## 用途

提供跨頁目的地與帳號操作。心情選餐的步驟切換屬於 [Progress](Progress.md)，不放進全域 Navigation。

## Structure

```text
App header
├── Brand / Home link
├── Primary destinations
└── Account actions

Mobile
├── Brand
├── Menu button
└── Collapsible menu
```

目前主要目的地：首頁、收藏清單、高星評價、每週心情。登出必須使用 POST form 並保留 CSRF，不可改成 GET link。

## Dimensions

- Header min-height：64px mobile、72px desktop
- Horizontal padding：Page gutter token
- Item target：至少 44 × 44px
- Item gap：`space.2` mobile、`space.4` desktop
- Logo 與產品名視為同一個 Home link

## States

- Current：使用 `aria-current="page"`，文字 weight 與 indicator 同時表達。
- Hover/Focus：不得造成 layout shift。
- Mobile open：Menu button 同步 `aria-expanded` 和 `aria-controls`。
- Signed-in：顯示 username，但不以 username 取代帳號區域標籤。

## Responsive Behavior

- 內容放不下時切為明確 Menu，不以水平捲動隱藏帳號操作。
- Menu 開啟後 Escape 可關閉，關閉後焦點回到 Menu button。
- 小型選餐流程可保留固定 Header；不得遮住 focus target 或錯誤訊息。
- Bottom Navigation 只在後續 Screen 證明有高頻跨頁需求時採用，最多 5 項。

## Current Django/CSS Contract

現有頁面使用 `.top-nav`；MoodFood 首頁草稿使用 `.moodfood-nav`、`#moodfood-menu-button`、`#moodfood-nav-actions`。後續應收斂為共用 include，但本文件不改模板架構。

## Future Tailwind / shadcn Mapping

桌面可映射 shadcn `NavigationMenu`；行動版可用 `Sheet`。帳號操作使用 `DropdownMenu` 時，登出仍需提交 POST，不可變成純連結。

```html
<header class="sticky top-0 z-40 border-b border-neutral-300 bg-neutral-50/95 backdrop-blur">
  <nav class="mx-auto flex min-h-16 max-w-[1200px] items-center justify-between px-4" aria-label="主要選單"></nav>
</header>
```

## Figma Spec

- Component set：`Navigation/AppHeader`
- Properties：`viewport`, `menuState`, `currentPage`, `signedIn`
- Nested instances：Brand、NavItem、Icon Button、Account
- Prototype：Menu open/close、current state、keyboard focus order

## Do / Don't

- Do：讓目前位置可辨識，保留 POST logout。
- Don't：把選餐步驟和網站主選單混在一起；不要只靠 hamburger icon 而沒有 label。
