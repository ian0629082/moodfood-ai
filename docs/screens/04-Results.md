# 04 · Results

Route：`/` 內的 Results stage。

## Screen Goal

以三間可比較的即時餐廳降低決策成本，清楚解釋推薦原因，並支援收藏、選擇、導航、換一批與不足時放寬搜尋。

## Components

[Progress](../components/Progress.md)、Results Header、Restaurant [Card](../components/Card.md)、[Chip](../components/Chip.md)、Favorite Icon Button、[Button](../components/Button.md)、Inline Notice、Empty/Error State。

## Layout

```text
Results heading + recommendation opening
Round 1 restaurant grid（最多 3）
Rescue prompt OR Change batch
Round 2 restaurant grid（需要時）
Start over
```

Mobile 單欄；tablet 2 欄；desktop 最多 3 欄。推薦理由不可因等高 Card 被截斷。選中餐廳後 CTA 轉為導航連結。

## States

- Loading：留在 Query context，成功後才顯示 Results。
- Success：1–3 cards + opening。
- Relaxed：顯示已放寬條件的持續提示。
- Rescue：結果不足，明確提供「放寬搜尋」與「重新推薦」。
- Round 2：排除首輪 place IDs，標示「次輪推薦」。
- Selected：記錄選擇，顯示導航；不可誤稱已完成訂位。
- Empty/Error：解釋下一步，不留空白 Grid。

## Motion

Card 可 stagger 40–60ms，但總進場不超過 `motion.emphasis`；Round 2 插入後平滑捲動，Reduced motion 使用立即定位。

## Data / API

- `POST /recommend/`：首輪與換一批。
- `POST /recommend/widen/`：不足時補足。
- `POST /favorites/toggle/`：收藏 Google Place snapshot。
- `POST /recommend/select/`：記錄選中餐廳供 MealFeedback。
- `GET /photo/?name=...`：後端照片代理。
- 導航 URL 由後端組成 Google Maps URL，不呼叫 Routes API。

## Tailwind Mapping

Card grid：`grid gap-6 md:grid-cols-2 xl:grid-cols-3`；notice 使用 semantic surface/border token，不直接寫警示 hex。

## Figma

- Frames：Success、Selected、Rescue、Round 2、Empty、Error。
- Restaurant Card variants：Photo/No Photo、Favorite、Selected、Long Content。
- Prototype 覆蓋 Widen、Change batch、Select、Start over。

## Accessibility / Acceptance

- [ ] 新結果有可理解的 focus 管理／live summary。
- [ ] 圖片 alt 依用途設定；裝飾或店家照片可用空 alt 搭配店名文字。
- [ ] 外部導航標示新分頁並使用安全 rel。
- [ ] 放寬條件不能隱性發生而不告知。
