# 06 · High Ratings

Route：`GET /high-ratings/`，需登入。

## Screen Goal

集中顯示使用者評為高星的餐廳，允許重新評分與導航；它是 MealFeedback 視圖，不是完整用餐 History。

## Components

[Navigation](../components/Navigation.md)、Page Header、Restaurant [Card](../components/Card.md)、Star Rating、[Button](../components/Button.md)、Empty State。

## Layout

```text
App Header
Page title + 高星定義
High-rating card grid OR Empty state
```

Rating control 與餐廳內容有清楚分區。Mobile 單欄；desktop 2–3 欄。

## States

- Populated：顯示目前 rating 與 rated date（若產品提供）。
- Rating hover/focus：預覽但不立即改資料。
- Saving：鎖定該 Card rating controls。
- Lowered below threshold：成功後移出清單。
- Error：恢復原 rating 並顯示 inline error。
- Empty：說明先選餐並完成評分。

## Motion

星等 hover 使用 `motion.fast`；保存後狀態使用 `motion.base`。Card 移除規則同 Favorites。

## Data / API

- Page：server-rendered 已評分 MealFeedback。
- `POST /feedback/rate/`：`{ placeId, rating: 1..5 }`。
- 不提供 History API，也不新增食物紀錄資料表。

## Tailwind Mapping

Rating group 使用 `inline-flex min-h-11 items-center gap-1`；Card grid 與 Favorites 共用 layout recipe。

## Figma

- Frames：Populated、Rating Preview、Saving、Removed、Error、Empty。
- Star component properties：`value`, `previewValue`, `state`, `size`。

## Accessibility / Acceptance

- [ ] Star rating 能以鍵盤選擇 1–5，並朗讀目前值。
- [ ] 不使用五個沒有 label 的圖示按鈕。
- [ ] 更新失敗不留下錯誤的樂觀狀態。
- [ ] 文件和 UI 不稱為完整 History。
