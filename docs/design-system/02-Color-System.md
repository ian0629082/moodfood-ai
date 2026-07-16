# Color System

MoodFood 使用暖棕作為主要行動色、鼠尾草綠作為陪伴與成功語意、暖中性色作為大面積背景。Primitive 色階不得直接代表狀態；元件應優先引用 Semantic token。

## Primary · Warm Brown

| Token | Value |
|---|---|
| `color.primary.50` | `#FAF6F2` |
| `color.primary.100` | `#F4ECE3` |
| `color.primary.200` | `#E7D8C3` |
| `color.primary.300` | `#D6BE9A` |
| `color.primary.400` | `#C39E6F` |
| `color.primary.500` | `#A67C52` |
| `color.primary.600` | `#8B6542` |
| `color.primary.700` | `#7A5A3A` |
| `color.primary.800` | `#5D432B` |
| `color.primary.900` | `#3C2A1A` |

## Secondary · Sage

| Token | Value |
|---|---|
| `color.sage.50` | `#F5F7F1` |
| `color.sage.100` | `#E9EEDF` |
| `color.sage.200` | `#D8E1C6` |
| `color.sage.300` | `#C1D0A6` |
| `color.sage.400` | `#A6B18A` |
| `color.sage.500` | `#82936F` |
| `color.sage.600` | `#6B785E` |
| `color.sage.700` | `#536049` |
| `color.sage.800` | `#3D4937` |
| `color.sage.900` | `#293225` |

## Neutral · Warm Gray

| Token | Value |
|---|---|
| `color.neutral.0` | `#FFFFFF` |
| `color.neutral.50` | `#FFFDF8` |
| `color.neutral.100` | `#FAF8F3` |
| `color.neutral.200` | `#F5F1EB` |
| `color.neutral.300` | `#E7E2D8` |
| `color.neutral.400` | `#CFC8BB` |
| `color.neutral.500` | `#9B9386` |
| `color.neutral.600` | `#766D60` |
| `color.neutral.700` | `#5C584F` |
| `color.neutral.800` | `#3D3A34` |
| `color.neutral.900` | `#24231F` |

## Semantic Tokens

| Token | Value | Usage |
|---|---|---|
| `color.canvas` | `neutral.50` | 頁面背景 |
| `color.surface` | `neutral.0` | Card、Dialog、Input |
| `color.surface.subtle` | `neutral.100` | 次層區塊 |
| `color.text.primary` | `neutral.900` | 標題與正文 |
| `color.text.secondary` | `neutral.700` | 輔助內容 |
| `color.text.muted` | `neutral.600` | Metadata；不可用於必要資訊 |
| `color.border.default` | `neutral.300` | 一般邊界 |
| `color.border.strong` | `neutral.400` | 強調邊界 |
| `color.action.primary` | `primary.700` | 主要按鈕、選取狀態 |
| `color.action.primary-hover` | `primary.800` | Hover |
| `color.action.primary-active` | `primary.900` | Active |
| `color.action.secondary` | `sage.600` | 次要正向操作 |
| `color.focus` | `sage.600` | Focus ring |
| `color.success` | `#3F7652` | 成功訊息 |
| `color.warning` | `#9A6515` | 警告訊息 |
| `color.danger` | `#A3463A` | 錯誤與破壞性操作 |
| `color.info` | `#355C7D` | 中性提示 |
| `color.disabled.bg` | `neutral.200` | Disabled 背景 |
| `color.disabled.text` | `neutral.600` | Disabled 文字 |

## Mood Data Colors

心情圖表固定使用以下色彩，並搭配文字、圖示或 pattern，不得只靠顏色辨識。

| Mood | Value |
|---|---|
| `mood.stressed` | `#355C7D` |
| `mood.sad` | `#7A9EBB` |
| `mood.happy` | `#E9A23B` |
| `mood.tired` | `#7FA681` |
| `mood.angry` | `#C96A5A` |
| `mood.bored` | `#B8B1A6` |

## Usage Rules

- 大面積背景使用 `canvas` 或 `surface`，不使用 Primary 500–900。
- 正文不可使用 `primary.400`、`sage.400` 或更淺色階。
- Focus ring 必須在背景上清楚可見，不能只改 border color。
- 錯誤、成功和圖表狀態必須同時提供文字或圖示。
- 上線前依 [Accessibility](07-Accessibility.md) 實測文字與控制項對比。
