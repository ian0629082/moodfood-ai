# 01 · Home

Route：`GET /`，需登入。Template：`recommendations/home.html` 的 `live-step-home`。

## Screen Goal

讓使用者在 5 秒內理解產品用途，取得位置並開始選餐；若有待評分餐廳，也能在不阻塞主流程下完成回饋。

## Components

[Navigation](../components/Navigation.md)、[Progress](../components/Progress.md)、Hero、Location Card、[Button](../components/Button.md)、Pending Feedback [Card](../components/Card.md)、Star Rating。

## Layout

```text
App Header
Time theme controls（可選，非主要任務）
Progress
Hero greeting ── Location / Start panel
Pending meal feedback（有資料才顯示）
Footer
```

- Content max width `1200px`，desktop hero 與開始面板可雙欄。
- Mobile 改為單欄：Greeting → Location → Start → Pending feedback。
- 主要 CTA 使用 Large Button；未取得位置前 disabled 並保留原因。

## States

- Initial：顯示「取得位置」，開始按鈕 disabled。
- Locating：按鈕 loading，禁止重複請求。
- Located：顯示成功文字，啟用開始。
- Permission denied / unsupported：顯示可重試說明，不責怪使用者。
- Returning profile：開始後直接前往 Query stage。
- Pending rating：0 筆不顯示；有資料時最多顯示後端限制筆數。
- Pending rating 預設收合為精簡提示列；展開後一次只顯示一間餐廳，評分成功後再切換下一間。

## Motion

Hero 僅使用低幅度 `motion.slow` 淡入；定位狀態使用 `motion.base`。不得用循環背景動畫干擾定位權限提示。Reduced motion 下直接切換。

## Data / API

- Geolocation：瀏覽器 `navigator.geolocation`，不呼叫 Geocoding API。
- `GET /feedback/pending/`：載入待評分項目。
- `POST /feedback/rate/`：`{ placeId, rating }`。
- Profile：讀取 `localStorage` key `dining-helper.profile.<username>`。

## Tailwind Mapping

外層建議 `mx-auto grid max-w-[1200px] gap-6 px-4 lg:grid-cols-[1.3fr_.7fr]`；值需映射 Foundation tokens，不直接散落 hex。

## Figma

- Frames：Home/Desktop 1440、Home/Mobile 390。
- Variants：Initial、Locating、Located、Denied、Pending Feedback。
- Prototype：Location success/failure → Start → Profile 或 Query。

## Accessibility / Acceptance

- [ ] 定位狀態以文字與 live region 表達。
- [ ] 所有控制項至少 44px，鍵盤可操作。
- [ ] disabled 開始按鈕旁可理解前置條件。
- [ ] Theme controls 不影響核心流程或閱讀順序。
- [ ] 200% zoom 下 CTA 與錯誤訊息不被遮住。
