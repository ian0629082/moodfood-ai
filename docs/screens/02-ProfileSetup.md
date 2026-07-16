# 02 · Profile Setup

Route：`/` 內的 Profile stage；只有該瀏覽器／帳號尚無 Profile 時顯示。

## Screen Goal

在不造成醫療承諾的前提下，收集推薦所需偏好；必填最少、可選內容清楚，使用者能在約 30 秒內完成。

## Components

[Progress](../components/Progress.md)、Form Card、Input、Select、[Chip](../components/Chip.md)、Inline Warning、[Dialog](../components/Dialog.md)、Primary [Button](../components/Button.md)。

## Layout

```text
Progress
Context aside: 為何需要資料
Form Card
├── Age / Gender（選填）
├── Health goal（單選）
├── Dietary restrictions（複選）
├── Spicy level（單選）
└── Save and continue
```

Desktop 可用說明側欄 + 內容主欄；mobile 維持單欄。Form section gap `space.8`，Card padding `space.6–8`。

## States and Validation

- Age 空白合法；填寫時必須在 1–100。
- Gender 可不透露。
- Health goal 與 spicy level 有明確預設值。
- 全素／奶蛋素／五辛素依目前互斥規則更新。
- 過敏選項顯示持續可見警語，提交時以統一 Dialog 確認。
- Save 成功後進入 Mood and Needs，不顯示假的後端同步。

## Motion

選取 Chip 使用 `motion.base`；警語與錯誤原地顯示，避免造成整頁大幅跳動。Dialog 遵循 Foundation motion。

## Data / API

不呼叫後端 API。資料只儲存在：

```text
localStorage: dining-helper.profile.<username>
```

資料欄位：`age`, `gender`, `healthGoal`, `dietaryRestrictions[]`, `spicyLevel`。不得寫入 Django model。

## Tailwind Mapping

主結構可用 `grid gap-6 lg:grid-cols-[320px_minmax(0,1fr)]`；Form Card 使用 `rounded-3xl border bg-surface p-6 lg:p-8`。

## Figma

- Frames：Profile/Desktop、Profile/Mobile。
- Variants：Default、Validation Error、Allergy Warning、Dialog Open。
- Form controls 使用 Library instance，不 detach。

## Accessibility / Acceptance

- [ ] 每組選項有 group label 與正確單／複選語意。
- [ ] 錯誤與欄位以 `aria-describedby` 關聯。
- [ ] Dialog focus 流程正確。
- [ ] 文案明確說明只存瀏覽器、不是醫療建議。
