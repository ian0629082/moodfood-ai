# Progress

參照：[Color](../design-system/02-Color-System.md) · [Typography](../design-system/03-Typography.md) · [Motion](../design-system/06-Motion.md)

## 用途

Progress 表達選餐流程位置或非同步工作狀態。流程 Stepper 與 Loading Progress 是兩種不同元件，不共用相同 ARIA 語意。

## Stepper

目前主流程固定四個語意階段：

```text
1 開始推薦 → 2 個人偏好 → 3 心情選擇 → 4 推薦結果
```

已有 Profile 時可以跳過第 2 階段，但畫面需清楚表達目前位置；跳過不代表刪除語意階段。

### States

- Upcoming：neutral border + secondary text。
- Current：Primary fill、粗體 label、`aria-current="step"`。
- Complete：Sage + check icon；若不可返回，不偽裝成連結。
- Error：在相關 Step 內容顯示錯誤，不只把圓點變紅。

### Layout

- Desktop：水平 4 steps，label 持續可見。
- Mobile：可使用 compact horizontal 或「步驟 2／4 + 當前標題」；不可只顯示一條無文字進度線。
- Connector 使用 2px，current/completed 填色不靠動畫決定狀態。

## Loading Progress

- 可計算進度才使用 determinate `role="progressbar"` 與數值。
- Google Places／OpenAI 無法準確估算時使用 spinner +「AI 正在找尋適合你的餐廳…」。
- 超過合理等待時間後提供重試或取消，不顯示假的百分比。

## Current Django/CSS Contract

MoodFood 草稿以 `.moodfood-progress`、`#moodfood-progress-fill` 和 `data-stage` 顯示四步，`moodfood_ui.js` 觀察各 `.live-step[hidden]`。既有步驟 ID 是功能契約，不可只為畫面改名。

## Future Tailwind / shadcn Mapping

shadcn `Progress` 適合 determinate bar；流程 Stepper 需自訂語意 HTML。不可用四個無 label 的 `Progress` 取代 Stepper。

## Figma Spec

- Component set：`Progress/Stepper`
- Properties：`currentStep`, `totalSteps`, `viewport`, `canNavigate`
- Nested component：`Progress/Step`，states Upcoming/Current/Complete/Error
- Loading component：`Progress/Loading`，states Spinner/Determinate/Error
- Prototype 不依靠動畫完成才更新狀態

## Accessibility

- Stepper 使用 `<ol>`，當前項目 `aria-current="step"`。
- 狀態文字可被朗讀，不只使用線條或顏色。
- Loading 區域設定 `aria-busy`，避免 live region 不斷重複宣告動畫。
