# Accessibility

目標基準為 WCAG 2.2 AA。無障礙不是最後補做的檢查，而是 Foundation、Component、Screen 與驗收共同的完成條件。

## Keyboard and Focus

- 所有功能都能以 Tab、Shift+Tab、Enter、Space 與必要的方向鍵完成。
- Focus 順序符合 DOM 與視覺閱讀順序，不使用正值 `tabindex`。
- `:focus-visible` 使用至少 2px ring 並與背景保持清楚對比。
- Dialog 開啟後移入焦點、限制焦點於 Dialog，關閉後回到觸發控制項。
- 隱藏內容使用 `hidden` 或正確的可存取隱藏方式，不只設 `opacity: 0`。

## Color and Contrast

- 一般文字對比至少 4.5:1；大型文字至少 3:1。
- UI 元件邊界、focus 與重要圖形至少 3:1。
- disabled 仍須可讀，但不依賴低對比來表達不可操作。
- 心情、成功、錯誤及選取狀態不得只靠顏色。
- 實作後使用瀏覽器與自動化工具測量，不能只憑 token 名稱判斷。

## Forms

- 每個 Input 都有持續可見的 `<label>`；placeholder 不取代 label。
- 必填、格式、限制與錯誤需以文字表達，並以 `aria-describedby` 關聯。
- 驗證失敗後將焦點移至錯誤摘要或第一個錯誤欄位。
- Toggle group 使用 `fieldset/legend` 或等效的 group label。
- Geolocation 被拒絕時提供可理解的重試說明，不責怪使用者。

## Dynamic Content

- API loading 使用 `aria-busy="true"`，必要狀態以適當的 live region 宣告。
- 推薦結果更新後，將焦點或程式化焦點移至結果標題並提供摘要。
- Toast 不承載唯一的重要資訊；錯誤需保留在相關區域直到處理。
- 圖片提供符合用途的 alt；純裝飾圖片使用空 alt。

## Responsive and Input

- 320 CSS px 寬度與 200% zoom 下不產生雙向捲動，資料表等必要例外除外。
- 觸控目標至少 44 × 44px，相鄰目標保留 8px。
- 不限制裝置方向，也不依賴 hover 才能取得必要資訊。
- 動畫遵守 `prefers-reduced-motion`；配色應預留 forced-colors 模式。

## Charts

- Pie chart 同時提供文字摘要、數值與可讀的資料表或清單。
- Segment 有一致的 mood label；不得只用圖例色塊。
- Canvas 或 SVG 圖表不能成為唯一資訊來源。

## Definition of Done

- [ ] 僅鍵盤可完成核心選餐流程。
- [ ] Focus 清楚可見且順序合理。
- [ ] axe／Lighthouse 無已知 critical 或 serious 問題。
- [ ] 文字與元件對比通過 AA。
- [ ] 200% zoom 與 320px reflow 可用。
- [ ] Screen reader 可理解表單、狀態與結果更新。
- [ ] Reduced motion 下仍可完成全部操作。
