# MoodFood AI
# UI Master Prompt v1.0

## Project

MoodFood AI 是一個以手機為主的 AI 心情選餐 App。

設計風格：

- Apple Human Interface Guidelines
- Shadcn UI
- Organic / Biophilic
- Warm Earth Tone
- Mobile First

所有 UI 修改都必須遵守以下規範。

---

# Design Device

Design Frame

390 × 844 px

Mobile First

不得改成 Tablet 或 Desktop Layout。

---

# Hero Background (LOCK)

Hero Background 為固定設計。

背景圖片禁止修改：

- 尺寸
- 比例
- Scale
- Crop
- Position
- Border Radius
- Color
- Overlay
- Gradient

不得更換背景圖片。

不得重新生成背景。

背景圖片永遠保持目前樣式。

---

# Hero Layout

Hero 是一個完整區塊。

所有內容都必須位於 Hero Container 裡。

禁止：

把 Card 搬到 Hero 外。

禁止：

把 Button 搬到 Hero 外。

禁止：

新增第二個白色背景區。

Hero 必須保持：

Background

↓

Content

↓

Bottom Safe Area

---

# Hero Content Order

所有內容依照下面順序排列：

1. Greeting

Good Morning

Good Afternoon

Good Evening

2. Subtitle

3. Location Card

4. AI Recommendation Card

5. Primary Button

6. Secondary Button

不得改變順序。

---

# Layout Rules

使用：

display:flex;

flex-direction:column;

gap:24px;

不得使用：

position:absolute

margin-top:-*

translateY(-*)

translateX(-*)

只有背景裝飾可以 absolute。

---

# Spacing

Section Gap

24px

Card Padding

24px

Button Gap

16px

Content Padding

24px

Bottom Safe Area

32px

---

# Hero Height

不要修改背景圖片。

如果內容放不下：

增加 Hero Container 高度。

不是放大背景圖片。

背景圖片需持續 cover Hero。

不得把內容移到 Hero 外。

---

# Buttons

Primary

Height

56px

Radius

24px

Width

100%

Secondary

Height

48px

Radius

24px

---

# Cards

Location Card

AI Card

Recommendation Card

全部：

Radius

28px

Padding

24px

不得互相重疊。

---

# Typography

Greeting

34px

Bold

Subtitle

16px

Section Title

28px

Body

16px

Caption

14px

---

# UX Rules

所有內容必須：

容易閱讀

容易點擊

符合單手操作

不得：

重疊

裁切

超出版面

被背景遮住

---

# Responsive Rules

所有頁面：

Login

Register

Home

Mood

Budget

People

Purpose

Recommend

Weekly Mood

Profile

全部使用：

390px Mobile Layout。

---

# DO NOT

禁止：

❌ 修改 Hero 背景

❌ 放大背景圖片

❌ 裁切背景圖片

❌ 改變背景比例

❌ Hero 與內容拆開

❌ Button 重疊

❌ Card 重疊

❌ 使用 absolute 排版

❌ 使用負 margin

❌ 任意縮小文字

❌ 任意改變設計風格

---

# Goal

請保持目前 Hero 背景完全不變。

只重新排列前景內容。

所有元件需：

- 不重疊
- 保持 24px 間距
- 位於 Hero Container 內
- 符合 Apple Human Interface
- 維持 MoodFood AI 世界觀