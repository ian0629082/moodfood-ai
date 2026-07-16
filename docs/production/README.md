# 第五冊：Production Code

第五冊把前四冊的設計基礎、元件、畫面與開發規格落實到目前的 Django Template、原生 JavaScript 與 CSS。實作不得改變既有 URL、API payload、表單 ID、CSRF、登入權限或以 username 區分的 Profile localStorage key。

## 實作順序

1. Home：四時段底圖、定位、AI 推薦入口與底部導覽。
2. Profile Setup：年齡、性別、健康方向、飲食限制與辣度。
3. Mood and Needs：心情、動機、價位與距離。
4. Results：推薦清單、換一批、放寬搜尋與回饋。
5. Supporting Screens：收藏、高評分紀錄、每週心情與帳號頁。
6. Verification：手機版、鍵盤操作、錯誤狀態、Django tests 與 `manage.py check`。

## 不變契約

- 首頁仍為 `/`，由 `recommendations.urls` 管理。
- Profile 仍只存於 `dining-helper.profile.<username>`。
- 餐廳資料仍由後端 Google Places Text Search 取得。
- 不新增拍照、食物日記、Routes API 或 Geocoding API。
- 不新增 model、migration、套件或 URL，除非後續需求明確要求。

## 每個畫面的完成條件

- 主要手機寬度下不溢位、不重疊，內容順序與參考圖一致。
- 所有互動保留 default、selected、focus、disabled、loading 與 error 狀態。
- 既有 JavaScript selector、資料格式與流程測試通過。
- 執行 `python manage.py check` 與相關 Django tests。

