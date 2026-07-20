# Spacing, Layout and Shape

所有間距使用 4px 基準。元件與畫面不得任意加入 `18px`、`27px` 等未定義值。

## Spacing Scale

| Token | Value | Common usage |
|---|---:|---|
| `space.0` | 0 | Reset |
| `space.1` | 4px | Icon 內部微距 |
| `space.2` | 8px | Icon 與文字、緊密內容 |
| `space.3` | 12px | Chip、緊密欄位 |
| `space.4` | 16px | 預設內容間距 |
| `space.5` | 20px | 小 Card padding |
| `space.6` | 24px | 標準 Card padding、Grid gap |
| `space.8` | 32px | 區塊內的大間距 |
| `space.10` | 40px | 區段間距 |
| `space.12` | 48px | 桌面區段間距 |
| `space.16` | 64px | Screen 大區段 |
| `space.20` | 80px | Hero 上下留白 |

## Layout

- `layout.app.max`: `390px`（設計基準 `390 × 844px`）
- `layout.reading.max`: `720px`
- Page gutter / Safe Area：所有手機頁面固定 `24px`
- Desktop：App 維持 `max-width: 390px; width: 100%` 並置中，不放大 UI
- Grid：手機 4 欄、平板 8 欄、桌面 12 欄
- Grid gap：手機 `16px`、桌面 `24px`
- Breakpoint 僅描述內容需要，不以特定裝置命名：`640px`、`768px`、`1024px`、`1280px`

單頁工作台保持內容中心對齊。步驟流程在窄螢幕為單欄，在空間足夠時才拆為說明側欄與表單主欄。

## Radius

| Token | Value | Usage |
|---|---:|---|
| `radius.sm` | 8px | Tooltip、小標籤 |
| `radius.md` | 12px | Input、Button |
| `radius.lg` | 16px | 小 Card |
| `radius.xl` | 24px | 主要 Card、Dialog |
| `radius.full` | 999px | Chip、圓形控制項 |

## Elevation

```css
--shadow-sm: 0 2px 8px rgb(60 42 26 / 8%);
--shadow-md: 0 10px 28px rgb(60 42 26 / 12%);
--shadow-lg: 0 20px 48px rgb(60 42 26 / 16%);
```

- `sm`：可互動 Card 的靜止狀態。
- `md`：浮起 Card、Dropdown。
- `lg`：Dialog；同一畫面不超過一個。
- 不以陰影取代 border 或 focus ring。

## Touch and Density

- 所有可點擊目標至少 `48 × 48px`。
- Input 與主要／次要 Button 固定高度 `56px`；主要按鈕寬度 `100%`、radius `24px`。
- 相鄰觸控目標至少保留 `8px`。
- Card 高度由內容決定；只有同一 Grid 需要視覺對齊時才設定一致的 `min-height`。
