# 07 · Weekly Mood

Route：`GET /moods/weekly/`，需登入。

## Screen Goal

讓使用者快速看懂指定週的心情分布與每日變化，並提供溫和、不具醫療診斷意味的 AI 提醒。

## Components

[Navigation](../components/Navigation.md)、Week Navigation、Metric [Card](../components/Card.md)、[Pie Chart](../components/PieChart.md)、Legend、[Timeline](../components/Timeline.md)、AI Reminder Card、Empty State。

## Layout

```text
App Header
Title + week range + previous/current/next controls
Donut chart ── Mood summary
Seven-day timeline
AI reminder
```

Mobile 改為 Chart → Summary → Timeline；不把圖表與 legend 分離到無法對照的位置。

## States

- Data：chart、summary、timeline 使用同一份資料。
- Empty：不畫全 0 圓餅，提供開始選餐 CTA。
- Changing week：保留 layout，更新 loading 狀態。
- API error：保留目前週標題並提供重試。
- Reminder unavailable：顯示安全 fallback，不阻止統計。

## Motion

換週使用 `motion.base` fade；Chart 動畫最多 `motion.slow`，Reduced motion 關閉。不得旋轉整張圓餅作裝飾。

## Data / API

- `GET /api/moods/weekly/?date=YYYY-MM-DD`：回傳指定日期所在週的個人統計。
- 初始頁面可 server-render；Chart.js 只負責視覺化。
- AI reminder 失敗使用後端 fallback，不作醫療判斷。

## Tailwind Mapping

Dashboard grid：`grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(320px,.8fr)]`；Timeline 佔完整列。

## Figma

- Frames：Data/Desktop、Data/Mobile、Empty、Loading、Error。
- Chart variants：1 mood、mixed、all zero。
- Week navigation prototype 包含邊界與 Today state。

## Accessibility / Acceptance

- [ ] Chart 有鄰近數值清單，顏色不是唯一資訊。
- [ ] Week controls 有完整日期 accessible name。
- [ ] Timeline 使用 ordered list。
- [ ] AI 文案明確不是醫療建議且不製造焦慮。
