# 03 · Mood and Needs

Route：`/` 內的 Query stage。

## Screen Goal

讓使用者在 10–15 秒內完成心情、用餐動機、價位與距離設定，直接送出推薦；不拆成多個不必要 Screen。

## Components

[Progress](../components/Progress.md)、Form Card、Mood Selectable [Chip](../components/Chip.md)、Motivation Chip、Price Chip、Distance Range、[Button](../components/Button.md)、Inline Loading/Error。

## Layout

```text
Progress
Context aside
Query Card
├── Mood grid（required）
├── Motivation grid（required）
├── Price level（default $$）
├── Distance range（default 2 公里）
└── Recommend CTA
Loading / Error region
```

Mood 與 Motivation mobile 使用 2 欄或單欄，以 label 不被截斷為準。價格與距離 desktop 可並排，mobile 垂直排列。

## Interaction

- Mood、Motivation 為單選；選擇後保持清楚的 selected state。
- Price levels 1–4；預設 2。
- Distance 1–10 公里、step 0.5；即時更新文字值。
- Mood 或 Motivation 未選時 Recommend disabled。
- 提交後鎖定 CTA、顯示具體 loading 文案，成功切到 Results。

## Motion

Chip select 使用 color + check + `motion.base`，不使用強烈 bounce。前進 Results 可淡出／輕移 16px；Reduced motion 直接切換。

## Data / API

按下推薦才 `POST /recommend/`：

```json
{
  "lat": 24.0,
  "lng": 120.0,
  "distanceKm": 2,
  "mood": "happy",
  "motivation": "treat",
  "priceLevel": 2,
  "profile": {},
  "round": 1,
  "excludePlaceIds": [],
  "tierQueries": null
}
```

沒有 `/api/mood`、People 或 Confirm API；不得在文件中虛構。

## Tailwind Mapping

Choice grid 使用 `grid grid-cols-2 gap-3 md:gap-4`，主要區段 `space-y-8`，CTA `min-h-14 w-full rounded-xl`。

## Figma

- Frames：Query/Default、Query/Ready、Query/Loading、Query/Error。
- Prototype：Required selection → enabled CTA → Results。
- Mood、Motivation、Price 使用 Chip component variants。

## Accessibility / Acceptance

- [ ] Range 有可見 label、目前值與鍵盤操作。
- [ ] Selected 不只靠顏色。
- [ ] Loading 設 `aria-busy`，錯誤可持續讀取。
- [ ] Tab order 符合視覺順序。
