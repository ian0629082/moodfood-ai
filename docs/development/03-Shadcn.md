# shadcn/ui Mapping

shadcn/ui 是未來 React 架構的元件起點，不是可直接套皮的完整 MoodFood Design System。[官方說明](https://ui.shadcn.com/docs)將它定位為 open code／code distribution；導入後，元件原始碼由專案擁有，團隊必須負責 token、可及性、版本更新與測試。本頁最後核對日期：2026-07-15。

## Mapping Table

| MoodFood component | Suggested primitive | Required customization |
|---|---|---|
| Button | `Button` | MoodFood variants、56px large、loading |
| Surface Card | `Card` | radius、border、shadow、density |
| Selectable Card | `ToggleGroup` / native radio | 選取語意、整卡 hit area |
| Chip | `Badge` / `Toggle` | interactive 與 static 分離 |
| Navigation | semantic nav + `Button` | current page、mobile behavior |
| Dialog | `AlertDialog` / `Dialog` | destructive intent、focus return |
| Progress | `Progress` | step label 與文字狀態 |
| Timeline | custom semantic list | 日期、現在位置、空狀態 |
| Pie Chart | chart library + table/list | 非色彩替代內容 |

## Button Contract

```tsx
<Button variant="primary" size="lg" className="rounded-full">
  幫我推薦餐廳
</Button>
```

專案的 `variant="primary"` 不應只是 alias；它必須引用 `action.primary` semantic token，並包含 hover、active、focus-visible、disabled 和 loading。Icon-only button 必須有 `aria-label`。目前官方 Button 也提供 `variant`、`size` 與 spinner pattern；MoodFood 仍要以自身規範覆寫視覺語意。

## Form Contract

- React Hook Form／schema validator 不是導入 shadcn 的必要條件；先由產品資料契約決定。
- Label 必須指向 control；錯誤訊息使用 `aria-describedby`。
- 心情單選適合 radio group，不以數個無語意 Card click handler 取代。
- 過敏設定屬高風險偏好，需保留非醫療建議與確認提示。

## Dialog Contract

- 清除偏好使用 `AlertDialog`，預設 focus 放在取消／保留選項。
- 關閉後 focus 回到觸發控制項。
- Esc、overlay click 與 destructive action 的行為需明確。
- 不在 Dialog 裡再開第二層 Dialog。

## Adoption Checklist

- [ ] 已有 React 架構與鎖定的 package manager。
- [ ] 色彩、radius、font 已映射 MoodFood token。
- [ ] dark mode 未經產品定義前不自行啟用。
- [ ] 元件文件與 Component Library 的 variants 一致。
- [ ] 使用鍵盤與 screen reader 驗證，不只跑視覺 snapshot。
- [ ] 保留 Django API 的 CSRF、session authentication 與錯誤契約。
