# Card

參照：[Color](../design-system/02-Color-System.md) · [Spacing](../design-system/04-Spacing.md) · [Motion](../design-system/06-Motion.md)

## 用途

將同一任務或同一筆資料組成可掃讀的區塊。Card 不是所有內容的預設容器；只有需要分組、比較、選取或提升層級時使用。

## Variants

| Variant | Usage |
|---|---|
| Surface | 表單、設定區塊 |
| Selectable | 心情或目的選項；整張可操作 |
| Restaurant | 圖片、名稱、距離、價位、理由及 CTA |
| Metric | 每週心情統計與摘要 |
| Feedback | 待評分餐廳、AI 提醒 |

## Anatomy

```text
Optional media
Header: title + metadata/action
Body: description or structured data
Footer: supporting action(s)
```

Restaurant Card 固定順序：照片 → 名稱／收藏 → 類別與價位 → 地址／距離 → 推薦理由 → 行動。缺少照片時保留相同容器並顯示文字替代，不讓版面跳動。

## Dimensions

- Padding：Compact `space.4`、Default `space.6`、Large `space.8`
- Gap：`space.3` 或 `space.4`
- Radius：`radius.lg`；主要工作 Card 可用 `radius.xl`
- Border：1px `border.default`
- Elevation：`shadow-sm`；Dialog 以外不使用 `shadow-lg`
- 高度由內容決定；比較 Grid 可設定共同 `min-height`，不截斷文字硬湊高度。

## States

- Static：無 hover 位移，不顯示 pointer cursor。
- Interactive：hover border 加深或上移 2px；整張必須是真正的 link/button。
- Selected：Primary border + 淺 Primary surface + check icon。
- Loading：保留版面骨架；超過約 400ms 才顯示 skeleton。
- Empty/Error：說明原因及下一個可行動作。

## Current Django/CSS Contract

現有主要類別為 `.live-card`、`.favorite-card`、`.mood-card`、`.live-pending-card`。推薦 Card 由 `live_recommend.js` 產生；調整 markup 時必須同步測試收藏、選擇、導航與第二批推薦。

## Future Tailwind / shadcn Mapping

```html
<article class="rounded-3xl border border-neutral-300 bg-white p-6 shadow-sm">
  <!-- CardHeader / CardContent / CardFooter -->
</article>
```

可映射 shadcn `Card`, `CardHeader`, `CardContent`, `CardFooter`。Selectable Card 需自行補上 button/radio semantics，不能只替 `Card` 加 click handler。

## Figma Spec

- Component set：`Card`
- Properties：`type`, `state`, `media`, `action`, `density`
- Auto Layout：vertical，Default gap 16
- Nested instances：Button、Chip、Icon Button
- Restaurant Card：media ratio 16:9，缺圖 variant 必須存在
- 驗收寬度：320px container、雙欄及三欄 Grid

## Do / Don't

- Do：讓整張資料有明確視覺層級和單一主要 CTA。
- Don't：巢狀 Card 超過兩層；不要讓 Card hover 暗示它可點，但實際只能點小按鈕。
