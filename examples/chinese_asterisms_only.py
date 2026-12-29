"""台北市星空圖 —— 全中國星座與星名版本（starplot 0.23 API）。

完全不繪製 IAU 星座連線與西洋星名：

* 星座連線與星官名稱全部來自 Stellarium chinese 資料（`chinese_stellarium`）
* 星星一律以中國星名標示，且只標星官端點星（`asterism_hips`），
  並使用 `SPARSE_NAMES` 讓星名彼此避讓，避免糊成一片
* 星官連線顏色直接沿用目前 style 的 IAU 星座連線設定，換 style 自動跟隨
* 背景漸層把南方（offset 0）整體壓暗一檔

執行前需要 cairo（PNG 匯入用）。Windows 上可把含 `libcairo-2.dll` 的目錄
（例：Inkscape 的 `bin`）加進 PATH。
"""

import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from starplot import Observer, ZenithPlot, _
from starplot.settings import settings
from starplot.styles import PlotStyle, extensions

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chinese_stellarium as cn

FONT_NAME = "Noto Sans TC"
MAGNITUDE_LIMIT = 4.6
OUTPUT_PATH = Path(__file__).resolve().parent / "chinese_asterisms_only.png"

tz = ZoneInfo("Asia/Taipei")
dt = datetime(2025, 12, 11, 22, 0, tzinfo=tz)

observer = Observer(dt=dt, lat=25.105497, lon=121.597366)

# 地平、月亮、行星、圖例等自帶標籤走 zh-TW 翻譯
settings.language = "zh-TW"

# 南方（漸層 bottom，offset 0）調暗版的 PRE_DAWN
PRE_DAWN_DARKER_SOUTH = (
    (0.0, "#c9a274"),
    (0.05, "#9a90b0"),
    (0.15, "#6b60b0"),
    (0.3, "#3a3882"),
    (0.45, "#1d1c58"),
    (0.7, "#000026"),
    (1.0, "#000000"),
)

style = PlotStyle().extend(
    extensions.BLUE_GOLD,
    {
        "axes": {
            "background": {"fill": {"stops": PRE_DAWN_DARKER_SOUTH, "type": "linear"}},
        }
    },
)
style.base.font_name = FONT_NAME
style.legend.location = "outside_bottom_right"

p = ZenithPlot(observer=observer, style=style, resolution=3600, autoscale=True)

p.horizon()
# 畫星但不畫西洋星名，改由中國星名標示
p.stars(where=[_.magnitude < MAGNITUDE_LIMIT], where_labels=[False])
p.moon()
p.planets()
p.ecliptic()
p.celestial_equator()
p.milky_way()

data = cn.load(language="zh_TW")

# 星官連線比照 IAU 星座連線的顏色；星官名金色、一定繪製（ALWAYS_PLOT）
iau_line = style.constellation.line
asterisms = cn.plot_asterisms(
    p,
    data,
    line_style={
        "line": {
            "stroke": iau_line.stroke,
            "width": iau_line.width,
            "opacity": iau_line.opacity,
        }
    },
    label_style={
        "font_size": 34,
        "fill": "#f0c878",
        "stroke": "#000000",
        "stroke_width": 2,
    },
)

# 星名帶黑色描邊避免與背景混色；SPARSE_NAMES 讓星名彼此避讓
names = cn.plot_star_names(
    p,
    data,
    style={
        "font_size": 22,
        "fill": "#dce6f0",
        "stroke": "#000000",
        "stroke_width": 1.5,
    },
    restrict_hips=cn.asterism_hips(data),
    collision_handler=cn.SPARSE_NAMES,
)

p.legend(f"台北市  {dt.strftime('%Y-%m-%d %H:%M')}")
p.export(str(OUTPUT_PATH))

print(f"星官 {asterisms} 個、星名 {names} 個 → {OUTPUT_PATH.name}")
