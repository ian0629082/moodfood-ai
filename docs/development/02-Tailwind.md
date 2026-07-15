# Tailwind Mapping

Tailwind 是未來選項。現行 Django/CSS 不應為了本文件直接加入建置流程。真正導入時，先建立 token，再遷移元件；禁止在 Screen 大量使用 arbitrary values。

## Token Mapping

以下概念設定以 Tailwind 4 的 CSS-first 寫法表示；`@theme` 會建立可用的 theme utilities。實際導入前仍需依鎖定版本核對 [Tailwind theme variables](https://tailwindcss.com/docs/theme)。本頁最後核對日期：2026-07-15。

```css
@import "tailwindcss";

@theme {
  --color-primary-50: #faf6f2;
  --color-primary-700: #7a5a3a;
  --color-primary-800: #5d432b;
  --color-primary-900: #3c2a1a;
  --color-sage-600: #6b785e;
  --color-neutral-50: #fffdf8;
  --color-neutral-300: #e7e2d8;
  --color-neutral-600: #766d60;
  --color-neutral-900: #24231f;

  --font-sans: "Noto Sans TC", "PingFang TC", "Microsoft JhengHei", system-ui, sans-serif;
  --radius-sm: 0.5rem;
  --radius-md: 0.75rem;
  --radius-lg: 1rem;
  --radius-xl: 1.5rem;
}
```

完整色階必須來自 [Color System](../design-system/02-Color-System.md)，不可只複製範例中出現的幾個值。Semantic token 建議留在 CSS variables：

```css
:root {
  --canvas: var(--color-neutral-50);
  --surface: #fff;
  --text-primary: var(--color-neutral-900);
  --action-primary: var(--color-primary-700);
  --focus: var(--color-sage-600);
}
```

## Component Example

```html
<button
  type="button"
  class="inline-flex min-h-12 items-center justify-center gap-2 rounded-xl bg-primary-700 px-5 font-bold text-white transition-colors hover:bg-primary-800 active:bg-primary-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sage-600 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:bg-neutral-300 disabled:text-neutral-600"
>
  開始推薦
</button>
```

若現行 JS 依賴 `id="live-start-btn"`，導入 class 時仍必須保留該 id；Tailwind class 不取代行為 hook。

## Layout Recipes

```html
<!-- Page container -->
<main class="mx-auto w-full max-w-[1200px] px-4 md:px-6 lg:px-8">
  <!-- Responsive restaurant grid -->
  <section class="grid grid-cols-1 gap-4 md:grid-cols-2 md:gap-6 xl:grid-cols-3">
  </section>
</main>
```

`max-w-[1200px]` 是 Foundation 已定義的 layout token；其他 arbitrary value 必須先回到 Foundation 討論。不要從螢幕截圖逐像素堆 class。

## 導入順序

1. 建立獨立實驗分支並更新 `requirements`／Node lockfile 規則。
2. 產出 Foundation token 與 base typography。
3. 先遷移 Button、Chip、Card，不先遷移整頁。
4. 同時保留現有 selector，逐頁視覺回歸。
5. 確認 production build、Django static collection 與 CSP。
6. 最後移除已無引用的舊 CSS。

## 禁止事項

- 不使用 `bg-[#7A5A3A]` 取代已有的 `bg-primary-700`。
- 不使用 `!important` 解決所有舊 CSS 衝突。
- 不在 runtime 拼接不完整的 class name；purge/build 可能無法辨識。
- 不把 Tailwind breakpoint 當裝置名稱；以內容何時需要換版判斷。
