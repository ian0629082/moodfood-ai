# MoodFood AI Screen Design

本目錄把 Design Foundation 與 Component Library 套用到目前已存在的 Django 畫面。文件描述資訊架構、狀態、資料與驗收條件，不新增路由或改變後端流程。

## Screen Map

| File | Route / Stage | Authentication |
|---|---|---|
| [01 Home](01-Home.md) | `/` · Home stage | Required |
| [02 Profile Setup](02-ProfileSetup.md) | `/` · Profile stage | Required |
| [03 Mood and Needs](03-MoodAndNeeds.md) | `/` · Query stage | Required |
| [04 Results](04-Results.md) | `/` · Results stage | Required |
| [05 Favorites](05-Favorites.md) | `/favorites/` | Required |
| [06 High Ratings](06-HighRatings.md) | `/high-ratings/` | Required |
| [07 Weekly Mood](07-WeeklyMood.md) | `/moods/weekly/` | Required |
| [08 Login](08-Login.md) | `/login/` | Public |
| [09 Register](09-Register.md) | `/register/` | Public |
| [10 Password Reset](10-PasswordReset.md) | `/password-reset/*` | Public |

## 與概念流程的對應

- Mood、Budget、Purpose 依現行產品合併為「心情與需求」，避免增加不必要步驟。
- People selector 目前沒有資料契約，不建立假畫面或 API。
- Confirm 不另設一頁；提交前的選取狀態留在同一 Query stage。
- History／returning prompt 不在目前產品範圍；已選餐廳後續由 MealFeedback、高星評價與每週心情處理。
- 拍照、食物辨識與食物日記仍明確排除。

## Screen 文件共同要求

每份 Screen 必須引用 Foundation token 與既有 Component，並涵蓋 Goal、Components、Layout、States、Motion、Data/API、Responsive、Accessibility、Figma 與驗收條件。未來 Tailwind mapping 是交付提示，不代表目前 Django 專案已安裝 Tailwind。
