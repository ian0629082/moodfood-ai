# 第六冊：QA、驗收與交付

第六冊負責驗證第五冊的 Production Code 是否能安全交付。測試範圍只涵蓋目前允許的「心情選餐廳」主線，不測試或建立拍照、食物日記與圖片上傳功能。

## 驗收順序

1. 自動化檢查：Django system check、完整 test suite、diff whitespace。
2. 流程契約：登入、定位、Profile、條件選擇、推薦、換一批、收藏與回饋。
3. 手機版視覺：320、390、430、512px 寬度，不重疊、不溢位、無多餘空白。
4. 狀態：default、selected、disabled、loading、empty、error。
5. 安全：API key 不進前端與 Git，`.env`、`db.sqlite3`、快取不納入提交。
6. 交付：列出 migration、套件、URL、測試方式與已知限制。

## 完成條件

- `python manage.py check` 無錯誤。
- `python manage.py test` 全數通過。
- `git diff --check` 無空白字元錯誤。
- `.env`、`db.sqlite3` 與 secrets 均未被 Git 追蹤。
- 手機主流程可從首頁完成一次推薦並顯示三間餐廳或明確錯誤訊息。
- 定位被拒絕、Places/OpenAI 未設定或外部服務失敗時，畫面不會無回應。

## 文件

- [自動化與流程測試矩陣](01-Test-Matrix.md)
- [手機版人工驗收](02-Mobile-Acceptance.md)
- [交付清單](03-Delivery-Checklist.md)

