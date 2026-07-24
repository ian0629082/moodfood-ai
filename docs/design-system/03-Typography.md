# Typography

繁體中文以清楚、穩定、跨平台為優先。第一階段不為字體增加外部 CDN 阻塞；若日後自託管字體，需保留相同 fallback。

## Font Family

```css
--font-sans: -apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang TC", "Noto Sans TC", "Microsoft JhengHei", sans-serif;
--font-mono: ui-monospace, "Cascadia Code", "SFMono-Regular", monospace;
```

介面與數字皆使用 Sans。Mono 只用於程式碼、token 與技術文件。

## Type Scale

| Token | Size / Line height | Weight | Usage |
|---|---|---|---|
| `type.display` | `34px / 1.2` | 700 | 手機 Hero；每頁最多一次 |
| `type.h1` | `30px / 1.25` | 700 | Screen 標題 |
| `type.h2` | `24px / 1.35` | 700 | 區段標題、Dialog 標題 |
| `type.h3` | `20px / 1.4` | 700 | Card 標題 |
| `type.body-lg` | `18px / 1.7` | 400 | 重要說明 |
| `type.body` | `16px / 1.65` | 400 | 正文、Input、Button |
| `type.body-sm` | `16px / 1.6` | 400 | 輔助文字 |
| `type.caption` | `16px / 1.5` | 500 | Metadata；非必要資訊 |
| `type.label` | `16px / 1.4` | 700 | 欄位標籤、Chip |

介面最小字級為 `16px`；正文不隨 viewport 縮小。

## Weight

- `400 Regular`：正文與說明。
- `500 Medium`：數字、caption、輕度強調。
- `700 Bold`：標題、標籤、主要按鈕。
- 不使用 300；低解析度中文筆畫容易消失。

## Writing Rules

- 使用台灣繁體中文，避免同一流程混用「您」與「你」；MoodFood 預設使用「你」。
- Button 採動詞開頭，如「取得位置」、「開始推薦」、「儲存偏好」。
- 錯誤訊息說明問題與下一步，不只寫「發生錯誤」。
- 數字與單位保留空格：`2 公里`、`5 分鐘`。
- 英文品牌名維持 `MoodFood AI`；一般標題不使用全大寫，kicker 除外。

## Readability

- 正文每行建議 28–40 個中文字，最長不超過約 44 個。
- 段落間距至少為一個 `space.4`。
- 不使用 justified alignment；中文正文靠左。
- 使用者放大到 200% 時不得截斷關鍵內容或阻止操作。
