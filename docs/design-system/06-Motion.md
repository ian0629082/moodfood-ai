# Motion

動畫用來解釋狀態轉換與建立回饋，不用來延後任務。外部 API 等待時間不可用無限裝飾動畫掩蓋，必須搭配清楚的 loading 文案。

## Duration

| Token | Value | Usage |
|---|---:|---|
| `motion.instant` | 0ms | Reduced motion、立即狀態 |
| `motion.fast` | 120ms | Hover、focus、顏色變化 |
| `motion.base` | 200ms | Button、Chip、Tooltip |
| `motion.slow` | 320ms | Card 展開、Dialog、步驟切換 |
| `motion.emphasis` | 480ms | 單次結果進場；避免重複 |

## Easing

```css
--ease-standard: cubic-bezier(.2, 0, 0, 1);
--ease-enter: cubic-bezier(0, 0, .2, 1);
--ease-exit: cubic-bezier(.4, 0, 1, 1);
```

## Interaction Patterns

- Hover：最多上移 `2px` 或 scale `1.01`，使用 `motion.fast`。
- Press：scale `0.98`，在 pointer release 後立即恢復。
- Select：背景、border 與 check icon 同步變化，不只做 pop。
- Step forward：舊內容淡出、新內容淡入並輕移 8–16px；DOM 閱讀順序不變。
- Dialog：backdrop fade + surface scale `0.98 → 1`，使用 `motion.slow`。
- Skeleton／spinner：只在預期等待超過約 400ms 時顯示。

## Reduced Motion

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    scroll-behavior: auto !important;
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}
```

- Reduced motion 下直接切換狀態，不以動畫結束事件驅動必要邏輯。
- 禁止自動播放的大幅位移、視差及閃爍。
- Loading 指示仍需保持可理解的靜態文字。

## Performance

優先動畫 `transform` 與 `opacity`，避免連續改變 width、height、top 或 box-shadow。一次步驟切換的動畫元素不超過主要內容群組與必要回饋。
