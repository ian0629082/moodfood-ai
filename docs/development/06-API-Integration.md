# API Integration

本文件記錄現行 Django 契約。真正的單一真實來源仍是 `recommendations/urls.py`、`views.py`、service types 與測試；後端變更時必須同步更新本文件與 README route 清單。

## Common Rules

- 所有產品 API 使用 Django session authentication；未登入會導向 login 或回傳非預期 HTML，client 必須辨識。
- POST JSON 必須帶 `Content-Type: application/json` 與 `X-CSRFToken`。
- 錯誤主要使用 `{ "error": "給使用者的訊息" }`。
- `429` 表示推薦請求過於頻繁；保留後端訊息並允許稍後重試。
- 不把完整 request、精確座標、Profile、cookie 或外部服務錯誤 secret 寫入瀏覽器 log。

```js
async function requestJson(url, options = {}) {
  const response = await fetch(url, {
    credentials: 'same-origin',
    ...options,
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': csrfToken,
      ...options.headers,
    },
  });
  const contentType = response.headers.get('content-type') || '';
  if (response.redirected || !contentType.includes('application/json')) {
    throw new Error('登入狀態已失效，請重新登入');
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || '服務暫時無法使用');
  return data;
}
```

## Endpoint Matrix

| Method | Path | Purpose |
|---|---|---|
| POST | `/recommend/` | 第一輪或第二輪推薦 |
| POST | `/recommend/widen/` | 第一輪不足時補足 |
| POST | `/favorites/toggle/` | 收藏／取消收藏 snapshot |
| POST | `/recommend/select/` | 記錄選中的餐廳 |
| GET | `/feedback/pending/` | 讀取未評分項目 |
| POST | `/feedback/rate/` | 提交 1–5 星 |
| GET | `/api/moods/weekly/?date=YYYY-MM-DD` | 指定週心情摘要 |
| GET | `/photo/?name=...` | 後端商家照片代理 |

## Recommendation

```json
{
  "lat": 24.1477,
  "lng": 120.6736,
  "distanceKm": 2,
  "mood": "happy",
  "motivation": "treat",
  "priceLevel": 2,
  "profile": {
    "age": 25,
    "gender": null,
    "healthGoal": "none",
    "dietaryRestrictions": [],
    "spicyLevel": 1,
    "excludedPlaceIds": []
  },
  "round": 1,
  "excludePlaceIds": [],
  "tierQueries": null
}
```

Round 1 response 包含 `round`、`relaxed`、`rescued`、`tierQueries`、`opening`、`restaurants`；Round 2 不保證有 `rescued` 或 `tierQueries`。Restaurant 使用 camelCase：

```json
{
  "placeId": "places/example",
  "name": "餐廳名稱",
  "address": "地址",
  "lat": 24.1477,
  "lng": 120.6736,
  "priceLevel": 2,
  "rating": 4.5,
  "priceMatched": true,
  "distanceKm": 1.2,
  "navigationUrl": "https://www.google.com/maps/dir/...",
  "category": "餐廳",
  "reason": "推薦理由",
  "photoUrl": "/photo/?name=...",
  "externalLinks": {},
  "isFavorite": false
}
```

前端不得自行呼叫 Geocoding、Routes、Places 或 OpenAI。導航 URL 是後端／服務層組出的一般 Google Maps URL，不代表 Routes API。

## Widen Search

Request 沿用 location、mood、motivation、price、profile，並必須帶 Round 1 的 `tierQueries`、已顯示的 `excludePlaceIds` 與 `needed`。Response：

```json
{ "restaurants": [] }
```

`needed` 由前端依目前張數計算，但後端仍需驗證；不要假設一定回滿三間。

## Favorites and Feedback

收藏 request 使用 `{ "restaurant": Restaurant }`，response 使用：

```json
{ "placeId": "places/example", "isFavorite": true, "restaurant": {} }
```

取消收藏可能不含 `restaurant`。選餐紀錄 request 使用 `{ "restaurant": Restaurant, "mood": "happy", "motivation": "treat" }`；它是非阻斷回饋，失敗不應讓導航按鈕失效。

評分 request：

```json
{ "placeId": "places/example", "rating": 5 }
```

只接受 1–5 整數。Pending response 為 `{ "pending": [...] }`；空陣列是正常狀態。

## Weekly Mood

`date` 必須為 ISO `YYYY-MM-DD`。Response 含：

```json
{
  "ok": true,
  "week": { "start": "2026-07-13", "end": "2026-07-19" },
  "total_days": 3,
  "items": [],
  "timeline": []
}
```

API 不回傳完整七日 `days`；Server-rendered weekly page 才使用該欄位。Chart 必須同時提供文字／列表，不可只用顏色。

## Failure UX

| Status / condition | UI behavior |
|---|---|
| 400 | 顯示具體欄位／流程錯誤，讓使用者修正 |
| 401/302 login HTML | 導向登入或提示 session 已失效 |
| 404 | 說明紀錄不存在，不無限重試 |
| 405 | 開發錯誤；記錄並修正 method |
| 429 | 顯示後端訊息、暫停重試按鈕 |
| 500 / network | 保留輸入、提供重試，不顯示內部 stack |
