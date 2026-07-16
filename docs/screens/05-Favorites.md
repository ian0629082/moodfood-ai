# 05 · Favorites

Route：`GET /favorites/`，需登入。

## Screen Goal

讓使用者快速重新查看已收藏的 Google Place snapshot，取消收藏或前往導航，不把 snapshot 誤導為永遠最新的店家資料。

## Components

[Navigation](../components/Navigation.md)、Page Header、Restaurant [Card](../components/Card.md)、Category [Chip](../components/Chip.md)、Remove [Button](../components/Button.md)、Empty State。

## Layout

```text
App Header
Page title + count/description
Favorites grid OR Empty state
```

Mobile 單欄、tablet 2 欄、desktop 3 欄。Card action 保持同一位置，但不得為等高截斷地址。

## States

- Populated：顯示 snapshot 資料與導航。
- Removing：只鎖定該 Card 的按鈕。
- Removed：從 Grid 移除並更新 count；最後一筆移除後顯示 Empty。
- Error：Card 保留並就地顯示可重試訊息。
- Empty：提供回首頁開始選餐 CTA。

## Motion

移除使用 `motion.base` fade/height collapse；Reduced motion 立即移除。不得先消失再等待失敗回應。

## Data / API

- Page：server-rendered `FavoriteRestaurant` snapshots。
- `POST /favorites/toggle/`：`{ placeId }` 取消；需 CSRF。
- Navigation 使用保存的 URL，不呼叫地圖 API。

## Tailwind Mapping

`mx-auto max-w-[1200px] px-4 py-8` + `grid gap-6 md:grid-cols-2 xl:grid-cols-3`。

## Figma

- Frames：Populated、Removing、Error、Empty。
- Card 重用 Restaurant variant；新增 Snapshot note 只在產品確認需要時使用。

## Accessibility / Acceptance

- [ ] 取消收藏按鈕 accessible name 包含餐廳名稱。
- [ ] 移除成功以適度 live message 宣告。
- [ ] 操作失敗後焦點仍在可重試位置。
- [ ] Empty CTA 可回到 `/`。
