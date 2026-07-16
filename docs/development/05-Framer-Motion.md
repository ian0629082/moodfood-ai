# Motion for React (Framer Motion) Mapping

現行 CSS 動畫以 [Motion Foundation](../design-system/06-Motion.md) 為準。Framer Motion 現行官方文件使用 **Motion for React** 與 `motion/react` import；它只在未來 React 遷移時使用，動畫不能延遲核心操作或掩蓋資料狀態。參考：[useReducedMotion](https://motion.dev/docs/react-use-reduced-motion)。本頁最後核對日期：2026-07-15。

## Motion Tokens

```ts
export const motionToken = {
  duration: { fast: 0.12, normal: 0.2, slow: 0.32 },
  ease: {
    standard: [0.2, 0, 0, 1],
    enter: [0, 0, 0, 1],
    exit: [0.3, 0, 1, 1],
  },
};
```

數值需與 Foundation 同步；不得由各元件各自定義 spring。自然療癒不等於慢，表單與推薦操作仍以回應清楚為先。

## Step Transition

```tsx
import { AnimatePresence, motion, useReducedMotion } from "motion/react";

const variants = {
  enter: { opacity: 0, x: 16 },
  center: { opacity: 1, x: 0 },
  exit: { opacity: 0, x: -16 },
};

<AnimatePresence mode="wait" initial={false}>
  <motion.section
    key={step}
    variants={variants}
    initial="enter"
    animate="center"
    exit="exit"
    transition={{ duration: 0.2, ease: [0.2, 0, 0, 1] }}
  />
</AnimatePresence>
```

切換完成後，要把 focus 移到新階段標題或第一個適合的控制項；視覺移動本身不會通知 screen reader。

## Reduced Motion

```tsx
const reduceMotion = useReducedMotion();

const transition = reduceMotion
  ? { duration: 0 }
  : { duration: 0.2, ease: [0.2, 0, 0, 1] };
```

Reduced motion 下保留狀態變化，但移除 slide、scale、parallax 與循環動畫。Loading 仍需文字，例如「推薦中…」，不可只顯示旋轉圖案。

## Allowed Patterns

- Button hover：最多上移 2px；pressed scale 0.98。
- Selectable Card：短促 border／background transition，可有輕微 pop。
- Screen change：16–24px 水平位移＋fade。
- Dialog：fade＋小幅 scale；focus trap 先於動畫。
- Skeleton：只在可感知等待後顯示，避免閃爍。

## Avoid

- 結果 Card 逐張延遲太久，導致第三張無法立刻操作。
- 對 height 使用不受控 layout animation，造成頁面跳動。
- 無限呼吸、漂浮或自動輪播。
- 用動畫取代成功、錯誤、選取或 loading 的文字／ARIA 狀態。
