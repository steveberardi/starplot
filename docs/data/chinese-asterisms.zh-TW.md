# 中國星官（Stellarium chinese）疊加層

English version: [chinese-asterisms.md](chinese-asterisms.md)

把 [Stellarium](https://stellarium.org/) 的 `chinese` 文化包（三垣二十八宿等中國星官）
疊加到 [starplot](https://starplot.org) 產出的星空圖上，完全不修改 starplot 核心。

## 檔案

| 檔案 | 說明 |
| --- | --- |
| `examples/chinese_stellarium.py` | 可重複使用的模組：載入資料、繪製星官連線與名稱、繪製中國星名 |
| `examples/chinese_asterisms.py` | 對照版：IAU 星座連線 + 中國星官（金色）同時顯示 |
| `examples/chinese_asterisms_only.py` | 純中國版：無任何 IAU 連線／西洋星名，星名全用中國星名 |
| `data/raw/chinese/index.zh_TW.json` | 繁中資料（Stellarium chinese 文化包） |
| `data/raw/chinese/zh_CN/index.zh_CN.json` | 簡中資料 |

![chinese_asterisms](./preview/starchart_test_chinese.png)
![chinese_asterisms_only](./preview/starchart_test_chinese_only.png)

## 資料規模與相容性

* **318 個星官**：連線以 HIP 星編號定義，端點共 1,403 顆 HIP 星，在 starplot 的
  Big Star Catalog 中只有 2 顆查不到（會被自動跳過）。
* 另有 3 個端點是深空天體（例：M45 昴星團），寫成 `"DSO:NGC6405"`，
  由 `starplot.DSO.get(ngc=...)` 解析。
* **3,053 個中國星名**（`common_names`，key 形如 `"HIP 17499"`）。

## 快速使用

```python
import chinese_stellarium as cn

data = cn.load(language="zh_TW")    # 或 "zh_CN" 讀簡中

# 1) 星官連線與名稱（名稱預設一定繪製）
asterisms = cn.plot_asterisms(p, data)

# 2) 只標星官端點星的中國星名，並讓星名彼此避讓
names = cn.plot_star_names(
    p,
    data,
    restrict_hips=cn.asterism_hips(data),
    collision_handler=cn.SPARSE_NAMES,
)
```

### API

| 函式 | 說明 |
| --- | --- |
| `load(language="zh_TW")` | 載入 Stellarium index JSON（`zh_TW` / `zh_CN`，也接受 `tw` / `cn`） |
| `plot_asterisms(p, data, line_style, label_style, label, pronunciation, collision_handler)` | 繪製星官連線與名稱，回傳實際繪製的星官數 |
| `plot_star_names(p, data, style, restrict_hips, max_names, collision_handler)` | 替已繪製的星星加中國星名，回傳送出的星名數 |
| `asterism_hips(data)` | 所有星官端點星 HIP 集合（不含 DSO 端點） |
| `star_names(data)` | HIP → 中國星名對應表 |
| `asterism_count(data)` | 資料中的星官總數 |

樣式沿用 starplot 的 style dict：連線是巢狀 `{"line": {...}}`，
文字顏色欄位是 `fill`（舊版 `font_color` 已不存在）。

## 標籤碰撞（重要）

starplot 的 `p.text()` 會做碰撞檢查：若找不到不被其他標籤／標記／連線壓到的
空位，就**靜默略過**這個標籤。因此在星名密集的區域（昴宿卡在畢宿、捲舌、天讒
之間），星官名稱整組消失。模組提供兩個策略：

* `ALWAYS_PLOT`（星官名稱預設）：全部碰撞都允許、`plot_on_fail=True`，
  名稱保證出現。
* `SPARSE_NAMES`（星名建議）：允許壓過星點與連線，但星名之間不重疊，
  找不到空位就不畫 → 圖面乾淨。

注意 `plot_star_names()` 的回傳值是「送給 `p.text()` 的次數」，不等於圖上
實際可見的標籤數（碰撞略過的不會計入差異）。若要核對實際繪出數量，
可輸出 SVG 後統計 `<text>` 節點。

## 其他注意事項

* **字型**：需要 CJK 字型，例：`style.base.font_name = "Noto Sans TC"`。
* **PNG 匯出需要 cairo**：Windows 上若出現 `no library called "cairo-2" was found`，
  把含 `libcairo-2.dll` 的目錄加進 PATH（例：`C:\Program Files\Inkscape\bin`）。
  該目錄若也有 `python.exe`，請改用絕對路徑叫直譯器，避免 shadowing。
  或改輸出 `.svg`（不需要 cairo）。
* **星名密度**：全部 3,053 個星名會糊成一片，所以範例只用 `restrict_hips`
  限縮在星官端點星，並用 `SPARSE_NAMES`；要更乾淨可收緊
  `p.stars(where=[_.magnitude < 3.5], ...)` 或給 `max_names`。
* **簡中版**：`cn.load(language="zh_CN")` 搭配 `settings.language = "zh-CN"`。

## 授權與來源

`data/raw/chinese/` 的 JSON 直接取自 Stellarium 的 `chinese` 文化包（未修改），
屬 Stellarium 專案授權範圍，此處僅作為資料來源使用，未重新授權。

## 執行範例

```powershell
python examples/chinese_asterisms.py        # → examples/chinese_asterisms.png
python examples/chinese_asterisms_only.py   # → examples/chinese_asterisms_only.png
```
