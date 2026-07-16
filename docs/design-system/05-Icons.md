# Icons

## Style

- 線性圖示為主，`24 × 24` viewBox、`2px` stroke、round cap 與 round join。
- 一般控制項使用 20px，主要空狀態可使用 32–48px。
- 圖示顏色繼承文字色，不在 SVG 中硬編 hex。
- 同一控制項不可混用 filled 與 outline 風格。

## Source Strategy

目前 Django 專案優先使用經審核的 inline SVG symbol，避免為少量圖示增加套件或外部 CDN。未來若導入 Lucide，需鎖定版本並建立允許清單，不直接散落複製 SVG。

建議的語意名稱：

```text
location, heart, heart-filled, star, refresh, chevron-left,
chevron-right, close, menu, user, logout, alert, check,
calendar, clock, restaurant, external-link
```

## Accessibility

- 純裝飾圖示使用 `aria-hidden="true"`。
- Icon-only Button 必須有可理解的 `aria-label`。
- 狀態不能只換圖示；收藏、錯誤、成功仍需文字或無障礙名稱。
- 功能圖示不使用 emoji，避免平台造型與朗讀結果不一致。
- SVG 不放 `<title>` 取代 Button label；名稱由外層控制項提供。

## Usage Rules

- 圖示與文字間距使用 `space.2`。
- 預設圖示放在文字前；「下一步」箭頭可放在文字後。
- 不使用旋轉代表不同語意，loading spinner 除外。
- 新增圖示前先搜尋現有 symbol，避免同義圖示重複。
