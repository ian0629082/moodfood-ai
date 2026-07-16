# Pie Chart

參照：[Color](../design-system/02-Color-System.md) · [Typography](../design-system/03-Typography.md) · [Accessibility](../design-system/07-Accessibility.md)

## 用途

呈現指定週內各心情的比例，快速回答「這週哪種心情最常出現」。Chart 是摘要，不是唯一資料來源；旁邊必須有數值清單或表格。

## Data Contract

固定 mood key 與 [Color System](../design-system/02-Color-System.md) 一致：`stressed`, `sad`, `happy`, `tired`, `angry`, `bored`。每筆至少包含 key、繁中 label、count；百分比由同一份資料計算。

## Anatomy

```text
Title + week range
Chart / empty state
Center summary (optional)
Legend with label, count and percentage
Accessible data summary
```

## Visual Rules

- Donut 優先於實心 Pie，內圈可顯示總紀錄數；不放裝飾圖片。
- Segment 使用固定 mood colors，跨週不重新配色。
- Segment 不使用 3D、陰影或爆炸位移。
- 小於 5% 的 segment 仍在 legend 顯示精確 count。
- 圖表尺寸 mobile 240–280px、desktop 280–360px；保持 1:1。

## States

- Loading：保留 chart 區域比例，顯示簡短 loading。
- Empty：不渲染 0 值圓餅，顯示「本週尚無心情紀錄」與回到選餐 CTA。
- Partial：只畫有值 segment，但 legend 可列出所有 mood 與 0。
- Error：保留日期與重試，不能顯示上一週資料假裝成功。

## Current Django/CSS Contract

目前 `weekly_moods.html` 使用 Chart.js 4，資料由 `json_script` 安全輸出並由 `weekly_moods.js` 建圖。外部 CDN 失敗時，文字摘要仍必須可讀；禁止把 JSON 直接插入可執行 script 字串。

## Future Tailwind / shadcn Mapping

Tailwind 只負責 chart 容器與 legend，Canvas 顏色必須從 Design tokens 取得。shadcn `ChartContainer` 可作 wrapper，但 chart library 與 accessible fallback 仍需明確實作。

## Figma Spec

- Component：`Chart/MoodDonut`
- Properties：`state`, `size`, `legendPosition`, `centerLabel`
- Mood segment 使用 Color Style／Variable，不手填 hex
- 建立 Empty、Loading、1 mood、6 moods variants
- 圖例使用 Auto Layout，count 與 percentage 為 text properties

## Accessibility

- Canvas 設簡短 accessible name，完整資料以鄰近 `<table>` 或 `<ul>` 提供。
- 圖例包含 mood label、count、percentage，不只顯示色塊。
- 百分比四捨五入後若不等於 100%，仍以 count 作為真實資料。
- 鍵盤使用者不需要逐一聚焦純裝飾 segment。
