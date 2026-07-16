# Button

參照：[Color](../design-system/02-Color-System.md) · [Typography](../design-system/03-Typography.md) · [Spacing](../design-system/04-Spacing.md) · [Accessibility](../design-system/07-Accessibility.md)

## 用途

觸發動作、提交資料或前往明確目的地。每個 Screen 原則上只有一個視覺最強的 Primary Button；純導覽使用 `<a>`，資料變更使用 `<button>`。

## Variants

| Variant | Usage | Token |
|---|---|---|
| Primary | 畫面主要行動 | `action.primary` / `primary-hover` / `primary-active` |
| Secondary | 替代或次要行動 | `surface`, `border.strong`, `text.primary` |
| Tertiary | 低優先文字動作 | transparent, `action.primary` |
| Destructive | 清除、取消收藏等破壞性動作 | `danger` |
| Icon | 選單、關閉等單一圖示 | 同上，必須有 accessible name |

## Sizes

| Size | Height | Horizontal padding | Text |
|---|---:|---:|---|
| Small | 40px | 16px | `type.body-sm` / 700 |
| Medium | 48px | 20px | `type.body` / 700 |
| Large | 56px | 24px | `type.body` / 700 |

最小寬度由內容決定；主要流程在手機可使用 `width: 100%`。Icon 與文字間距 `space.2`，radius 預設 `radius.md`，pill CTA 才使用 `radius.full`。

## States

- Hover：Primary 使用 `primary.800`，最多上移 2px。
- Active：使用 `primary.900` 並 scale 0.98。
- Focus-visible：2–3px `color.focus` ring，不能只改陰影。
- Disabled：使用 disabled tokens、移除 elevation；保留原因文字，不以 tooltip 作唯一說明。
- Loading：保留原寬度，顯示 spinner 與「推薦中…」等動詞；設定 `aria-busy="true"`。

## Current Django/CSS Contract

```html
<button type="button" class="live-btn live-btn-dark">開始推薦</button>
<button type="button" class="live-btn live-btn-light">重新推薦</button>
```

現有 JS 會依賴 Button 的 `id`、`data-*` 與 `disabled`，換樣式時不可移除。

## Future Tailwind / shadcn Mapping

```html
<button class="inline-flex min-h-12 items-center justify-center gap-2 rounded-xl bg-primary-700 px-5 font-bold text-white transition hover:bg-primary-800 active:scale-[.98] disabled:cursor-not-allowed disabled:bg-neutral-200 disabled:text-neutral-600">
  開始推薦
</button>
```

未來可映射 shadcn `Button` 的 `default`、`outline`、`ghost`、`destructive`；MoodFood tokens 由 CSS variables 注入，不直接使用 shadcn 預設色。

## Figma Spec

- Component set：`Button`
- Properties：`variant`, `size`, `state`, `iconLeading`, `iconTrailing`, `fullWidth`
- Auto Layout：horizontal、center、gap 8
- Text property：`label`
- Icon instance swap：20px
- 驗收狀態：Default、Hover、Pressed、Focus、Disabled、Loading

## Do / Don't

- Do：使用「取得位置」、「幫我推薦餐廳」等明確動詞。
- Don't：同一區域放兩個 Primary；不要用 `<div>` 模擬按鈕。
