# Timeline

參照：[Color](../design-system/02-Color-System.md) · [Spacing](../design-system/04-Spacing.md) · [Accessibility](../design-system/07-Accessibility.md)

## 用途

以時間順序呈現一週每日心情紀錄，協助使用者掃描變化，不作為編輯歷史或食物日記入口。

## Anatomy

```text
Timeline title / date range
Ordered list
└── Item
    ├── Date / weekday
    ├── Marker + connector
    ├── Mood label
    └── Optional count or supporting text
```

## Variants

- Weekly：固定七日，包含無資料日期。
- Event：只顯示有紀錄的事件；目前不使用。
- Compact：窄螢幕單行摘要，但仍保留完整 accessible text。

## Dimensions

- Item minimum target/row：44px
- Marker：12px；current day 16px + outline
- Connector：2px `border.default`
- Content gap：`space.3`
- Item gap：`space.4` mobile、`space.6` desktop

## States

- Recorded：Mood color + mood label。
- Empty day：Neutral marker +「尚無紀錄」。
- Today：增加 outline 與「今天」，不只改顏色。
- Selected week：由週次 Navigation 標題表示，不讓 Timeline 自行負責換週。
- Loading/Error：保留日期框架並提供狀態文字。

## Current Django/CSS Contract

每週心情頁使用 `.mood-timeline` 與後端輸出的七日資料。它是有順序的資料，應保留 `<ol>`；不要改成只靠絕對定位的裝飾線。

## Future Tailwind / shadcn Mapping

Timeline 為自訂 pattern，shadcn 無必要對應元件。可使用 `Card` 包住 `<ol>`，但資料語意仍在 list/item。

```html
<ol class="relative space-y-4 before:absolute before:bottom-4 before:left-[5px] before:top-4 before:w-0.5 before:bg-neutral-300">
  <!-- timeline items -->
</ol>
```

## Figma Spec

- Component set：`Timeline/Item`
- Properties：`state`, `mood`, `isToday`, `hasConnector`, `density`
- Parent：Auto Layout vertical，不使用手動固定座標
- Mood marker 必須與文字 label 一同存在
- 測試：全空、單筆、七日完整、長心情文字

## Accessibility

- 使用 `<ol>` 與可理解日期，例如「7 月 15 日，星期三」。
- Mood 色彩需有文字名稱；空白日也要可讀。
- 視覺 connector 設 `aria-hidden="true"`，不產生多餘朗讀。
