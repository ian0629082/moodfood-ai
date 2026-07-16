# 08 · Login

Route：`GET|POST /login/`，已登入者導向 `/`。

## Screen Goal

讓既有使用者以最少步驟安全登入，錯誤後能立即修正，忘記密碼時能找到重設入口。

## Components

Brand、Auth Card、Text Input、Password Input、Error Summary、Primary [Button](../components/Button.md)、Text Link。

## Layout

```text
Centered Auth Card
Brand / Title / Summary
Error summary（需要時）
Username
Password
Forgot password
Login CTA
Register link
```

Reading width 400–480px，mobile page gutter 16px。不要加入與登入無關的推薦 Hero 或底部主選單。

## States

- Default、Submitting、Invalid credentials、Session redirect。
- Error 不透露帳號是否存在。
- Submit 時避免重複送出，但不可清除已輸入 username。

## Motion

僅 Card `motion.slow` 淡入與錯誤 `motion.base` 顯示；Reduced motion 立即呈現。

## Data / API

HTML form `POST /login/` + CSRF，由 Django `LoginView` 處理。成功導向 `next` 或 `/`；不建立 JSON login API。

## Tailwind Mapping

`grid min-h-dvh place-items-center bg-canvas px-4 py-8`，Card `w-full max-w-md rounded-3xl bg-surface p-6 shadow-md`。

## Figma

- Frames：Default、Error、Submitting、Mobile keyboard-safe layout。
- Input variants：Default、Focus、Filled、Error。

## Accessibility / Acceptance

- [ ] Browser password manager 可辨識 username/current-password。
- [ ] Error summary 可被朗讀並連到欄位。
- [ ] 200% zoom 不遮住登入 CTA。
- [ ] 忘記密碼與註冊連結名稱清楚。
