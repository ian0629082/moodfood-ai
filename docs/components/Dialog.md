# Dialog

參照：[Color](../design-system/02-Color-System.md) · [Motion](../design-system/06-Motion.md) · [Accessibility](../design-system/07-Accessibility.md)

## 用途

Dialog 用於需要立即決定、具有風險或不能安全內嵌於目前內容的短任務。目前適用於清除個人偏好確認、飲食安全提醒與重要錯誤；一般提示優先使用 inline message。

## Variants

| Variant | Actions | Dismissible |
|---|---|---|
| Alert | 一個確認 | 視風險而定 |
| Confirm | 確認 + 取消 | 是 |
| Destructive | 危險確認 + 取消 | 是，預設焦點在取消 |
| Error | 重試／關閉 | 是 |

## Anatomy

```text
Backdrop
Dialog surface
├── Optional semantic icon
├── Title
├── Description
├── Optional detail
└── Action group
```

## Dimensions

- Width：`min(480px, calc(100vw - 32px))`
- Padding：`space.6` mobile、`space.8` desktop
- Radius：`radius.xl`
- Elevation：`shadow-lg`
- Actions：mobile 可垂直排列，desktop 依語言長度排列

## Behavior

- 開啟時保存觸發控制項並移入焦點。
- Confirm 的預設焦點放在安全選項；純 Alert 可放確認按鈕。
- Escape／backdrop 是否關閉由風險決定，行為必須一致。
- 關閉後焦點回到原觸發控制項。
- 非同步確認期間鎖定重複提交，保留 loading 與錯誤訊息。

## Current Django/CSS Contract

目前使用 SweetAlert2，由 `live_recommend.js` 的 wrapper 統一呼叫，視覺由 `sweetalert2-theme.css` 控制。不要在模板重建第二套 modal；所有確認需共用相同 token 與文字規則。

## Future Tailwind / shadcn Mapping

一般確認映射 shadcn `AlertDialog`；含表單或複雜內容才使用 `Dialog`。Destructive action 使用 danger token，不套用預設紅色而繞過 Design Foundation。

## Figma Spec

- Component set：`Dialog`
- Properties：`type`, `icon`, `actionCount`, `state`
- Overlay：black 32%，不以 backdrop blur 隱藏背景脈絡
- Prototype：Open、focus target、confirm loading、error、close
- 必備 variants：Confirm、Destructive、Alert、Error

## Accessibility

- 使用 `role="dialog"` 或 `alertdialog`、`aria-modal="true"`。
- Title 與 description 必須正確關聯。
- Focus trap 不得阻止瀏覽器或輔助工具必要操作。
- 不使用 Toast 取代需要確認的重要錯誤。
