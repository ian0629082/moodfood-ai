# 10 · Password Reset

Routes：`/password-reset/` → `/verify/` → `/confirm/` → `/done/`。

## Screen Goal

以一致、可恢復且不洩漏帳號存在性的四步流程完成密碼重設。

## Components

Auth Card、Email Input、Verification Code Input、Password Input、Error Summary、[Progress](../components/Progress.md)、Primary [Button](../components/Button.md)、Resend/Back Link。

## Flow and Layout

```text
1 Request: Email → 送出驗證碼
2 Verify: 6-digit code → 驗證
3 Confirm: New password + confirmation → 儲存
4 Done: Success message → 返回登入
```

每一步只顯示當下必要欄位。Card reading width 400–480px；步驟標題同時寫出「步驟 n／4」。

## States

- Request：default、invalid email、submitted generic response。
- Verify：default、invalid、expired、resend available。
- Confirm：password help、mismatch、expired session、saving。
- Done：success + Login CTA；瀏覽器返回時不可重複使用已失效 session。

## Motion

步驟轉換使用 `motion.base` 淡入；驗證碼倒數不做逐秒 live announcement。Reduced motion 直接切換。

## Data / API

全部使用 Django HTML form POST + CSRF，沒有公開 JSON API。驗證碼為 6 位數並受 session 與有效期限限制；畫面不得顯示是否存在對應帳號。本機開發信件出現在 console backend。

## Tailwind Mapping

共用 Login 的 auth shell；Code input 可使用單一可貼上的欄位，視覺上以 `tracking-[.35em] text-center` 呈現，不拆成六個難操作欄位。

## Figma

- Frames：Request、Verify、Expired、Confirm、Done、各步錯誤狀態。
- Prototype 覆蓋 resend、back、expired session 與完成返回 Login。

## Accessibility / Acceptance

- [ ] 驗證碼可貼上、支援數字鍵盤且有完整 label。
- [ ] 倒數不是唯一判斷過期的方法。
- [ ] 錯誤不洩漏帳號是否存在。
- [ ] 新密碼欄位支援 password manager。
- [ ] Done 有明確返回登入 CTA。
