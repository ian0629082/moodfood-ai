# 09 · Register

Route：`GET|POST /register/`。

## Screen Goal

讓新使用者建立必要帳號資料後直接進入選餐；註冊階段不要求心情食物偏好，Profile 在登入後另存於瀏覽器。

## Components

Brand、Auth Card、Text/Email/Password Input、Password Help、Error Summary、Primary [Button](../components/Button.md)、Login Link。

## Layout

```text
Title + concise value statement
Error summary
Username / Email
Password / Confirm password
Register CTA
Login link
```

Desktop 可將欄位排成兩欄，但閱讀與 Tab 順序必須逐列合理；mobile 一律單欄。

## States

- Default、Field validation、Duplicate/invalid data、Submitting、Success redirect。
- Password 要求在輸入前可見，不等失敗才顯示。
- 保留非敏感欄位值；密碼是否清除依 Django 安全行為。

## Motion

錯誤原地使用 `motion.base`；不對密碼強度做干擾性連續動畫。

## Data / API

HTML form `POST /register/` + CSRF。欄位：username、email、password1、password2。成功後依現有 view 登入／導向；不在此建立 Profile 或偏好資料表。

## Tailwind Mapping

Form 使用 `grid gap-4 md:grid-cols-2`，錯誤摘要跨完整欄，CTA 在窄螢幕 full width。

## Figma

- Frames：Default、Help Visible、Field Errors、Submitting、Mobile。
- 使用共用 Auth/Input/Button instances。

## Accessibility / Acceptance

- [ ] 每欄都有 label、autocomplete 與錯誤關聯。
- [ ] Password 規則可讀且不只靠顏色顯示符合狀態。
- [ ] Tab order 符合視覺順序。
- [ ] 文案不再宣稱註冊時設定心情食物偏好。
