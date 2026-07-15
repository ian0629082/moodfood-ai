# Chip

參照：[Color](../design-system/02-Color-System.md) · [Icons](../design-system/05-Icons.md) · [Accessibility](../design-system/07-Accessibility.md)

## 用途

Chip 用於快速選擇心情、用餐目的、價位、辣度和飲食限制，也可作為唯讀分類標籤。可操作 Chip 與唯讀 Badge 必須在語意和樣式上可區分。

## Types

| Type | Semantics | Example |
|---|---|---|
| Single select | Radio group | 價位、辣度、心情 |
| Multi select | Checkbox group | 飲食限制 |
| Filter | Toggle button | 篩選結果 |
| Tag | Non-interactive text | 餐廳類別 |
| Status | Text + icon | 已收藏、已評分 |

## Dimensions

- Height：Default 44px，Compact 36px 只限非核心桌面工具列
- Padding：12–16px horizontal
- Gap：8px
- Radius：`radius.full`
- Icon：18–20px
- Label：`type.label`

## States

- Default：Surface + `border.default`。
- Hover：`primary.50` + `border.strong`。
- Selected：`primary.700` background + white text + check icon。
- Focus-visible：獨立 focus ring，不與 selected border 混為一體。
- Disabled：保留 label，使用 disabled tokens。
- Error：在 group 下方顯示文字，不把每顆 Chip 都塗紅。

## Interaction and Accessibility

- 單選組優先使用 radio semantics；多選組使用 checkbox semantics。
- 若使用 `<button>`，需同步 `aria-pressed`，不能只切換 CSS class。
- Group 需要可見標題，使用 `fieldset/legend` 或 `role="group"` + accessible name。
- 互斥飲食限制要在選擇時清楚更新狀態並提供說明。

## Current Django/CSS Contract

現有 `.live-toggle` 與 `.live-toggle-selected` 由 `live_recommend.js` 控制，值存於 `data-value`。重構時必須保留資料值，並補上 `aria-pressed` 或原生 input semantics。

## Future Tailwind / shadcn Mapping

```html
<button aria-pressed="true" class="min-h-11 rounded-full border border-primary-700 bg-primary-700 px-4 font-bold text-white">
  開心、想慶祝
</button>
```

shadcn 可使用 `Toggle` / `ToggleGroup`；唯讀標籤使用 `Badge`。不得以 `Badge` 實作可互動選項。

## Figma Spec

- Component set：`Chip`
- Properties：`type`, `state`, `size`, `icon`, `removable`
- Auto Layout：horizontal、center、gap 8
- Single/Multi select 建立不同語意 variant
- 長文字允許換行時改用 Selectable Card，不無限拉長 Chip

## Do / Don't

- Do：維持同一群組尺寸一致並支援鍵盤。
- Don't：只用顏色表示 selected；不要將超過兩行的內容塞進 Chip。
