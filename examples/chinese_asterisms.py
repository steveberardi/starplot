"""台北市星空圖 + Stellarium 中國星官疊加（starplot 0.23 API）。

對照版：保留 IAU 星座連線與西洋亮星名，再用 `chinese_stellarium` 把中國星官
連線（金色）與星官名稱疊加在同一張圖上，方便比較兩套星空體系。

純中國版本見 `chinese_asterisms_only.py`。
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
OUTPUT_PATH = Path(__file__).resolve().parent / "chinese_asterisms.png"

tz = ZoneInfo("Asia/Taipei")
dt = datetime(2025, 12, 11, 22, 0, tzinfo=tz)

observer = Observer(dt=dt, lat=25.105497, lon=121.597366)

# 地平、月亮、行星、圖例等自帶標籤走 zh-TW 翻譯
settings.language = "zh-TW"

style = PlotStyle().extend(
    extensions.BLUE_GOLD,
    extensions.GRADIENT_PRE_DAWN,
)
style.base.font_name = FONT_NAME
style.legend.location = "outside_bottom_right"
# 關掉 IAU 星座標籤，避免與中國星官標籤混在一起
style.constellation.label.font_size = 0

p = ZenithPlot(observer=observer, style=style, resolution=3600, autoscale=True)

p.horizon()
p.constellations()
p.stars(where=[_.magnitude < MAGNITUDE_LIMIT], where_labels=[_.magnitude < 1.5])
p.moon()
p.planets()
p.ecliptic()
p.celestial_equator()
p.milky_way()

data = cn.load(language="zh_TW")
# 中國星官用金色，與 style 的青綠色 IAU 連線區分
asterisms = cn.plot_asterisms(
    p,
    data,
    line_style={"line": {"stroke": "#e8b04a", "width": 2, "opacity": 0.85}},
    label_style={
        "font_size": 34,
        "fill": "#f0c878",
        "stroke": "#000000",
        "stroke_width": 2,
    },
)

p.legend(f"台北市  {dt.strftime('%Y-%m-%d %H:%M')}")
p.export(str(OUTPUT_PATH))

print(f"星官 {asterisms} 個 → {OUTPUT_PATH.name}")
