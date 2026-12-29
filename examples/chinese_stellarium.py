"""Stellarium 中國星官（Chinese asterisms）overlay for starplot。

把 Stellarium `chinese` 文化包的資料疊加到任何 starplot 圖（MapPlot /
ZenithPlot / OpticPlot）上：

* 318 個中國星官（二十八宿、三垣、以及增Stars 等）的連線與名稱
* 3,053 個中國星名（HIP → 中文名）

Stellarium 用 HIP 編號定義星官端點，starplot 的星表同樣以 HIP 為主鍵，
所以兩邊可以直接對接；少數端點是深空天體（例：M45 昴星團），寫成
`"DSO:NGC6405"` 這類字串，由 [DSO.get][starplot.DSO.get] 解析。

資料來源（取自 Stellarium 的 `chinese` 文化包，存放在 repo 的 `data/raw/chinese/`；
檔名以 `zh_TW` / `zh_CN` 區分繁簡）：

* 繁中：`data/raw/chinese/index.zh_TW.json`
* 簡中：`data/raw/chinese/zh_CN/index.zh_CN.json`

用法::

    import chinese_stellarium as cn

    data = cn.load(language="zh_TW")        # 只讀一次，重複使用
    cn.plot_asterisms(p, data)              # 星官連線 + 星官名
    cn.plot_star_names(                     # 中國星名（只標星官端點星）
        p,
        data,
        restrict_hips=cn.asterism_hips(data),
        collision_handler=cn.SPARSE_NAMES,  # 星名避讓，避免過密
    )
"""

import json
import math
from collections.abc import Iterable
from pathlib import Path

from starplot import CollisionHandler, DSO, Star

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "raw" / "chinese"

# Stellarium 的 chinese 文化包以檔名後綴區分繁簡：
# data/raw/chinese/index.zh_TW.json 與 data/raw/chinese/zh_CN/index.zh_CN.json
_LANGUAGE_ALIASES = {"tw": "zh_TW", "cn": "zh_CN", "zh_tw": "zh_TW", "zh_cn": "zh_CN"}

_INDEX_FILES = {"zh_TW": "index.zh_TW.json", "zh_CN": "zh_CN/index.zh_CN.json"}

#: 星官名稱的預設策略：一定要畫出來。
#: starplot 的 `p.text()` 找不到「沒被別的東西壓到」的空位時會靜默略過，
#: 密集區（例如昴宿被畢宿、卷舌、天讒包圍）就會整個名稱消失。
ALWAYS_PLOT = CollisionHandler(
    allow_clipped=True,
    allow_label_collisions=True,
    allow_marker_collisions=True,
    allow_constellation_line_collisions=True,
    plot_on_fail=True,
)

#: 大量星名的建議策略：讓位給別的文字，找不到位置就不畫。
#: 星點與連線可以壓過，但 label 之間不重疊。
SPARSE_NAMES = CollisionHandler(
    allow_clipped=True,
    allow_marker_collisions=True,
    allow_constellation_line_collisions=True,
)

_star_cache: dict[int, Star | None] = {}
_dso_cache: dict[str, tuple[float, float] | None] = {}


def load(language: str = "zh_TW") -> dict:
    """載入 Stellarium chinese 文化包。

    Args:
        language: `"zh_TW"`（繁中，預設）或 `"zh_CN"`（簡中）；
            也接受 `"tw"` / `"cn"` 縮寫。

    Returns:
        Stellarium index 字典，關鍵欄位為 `constellations`（星官連線與名稱）
        與 `common_names`（星名，key 形如 `"HIP 17499"`）。

    Raises:
        ValueError: language 不是支援的語言代碼
    """
    try:
        filename = _INDEX_FILES[_language(language)]
    except KeyError:
        supported = ", ".join(sorted(_INDEX_FILES))
        raise ValueError(f"不支援的語言 {language!r}（可用：{supported}）") from None

    with open(DATA_DIR / filename, encoding="utf-8") as f:
        return json.load(f)


def _language(language: str) -> str:
    """語言代碼正規化：tw/zh_TW → zh_TW，cn/zh_CN → zh_CN。"""
    return _LANGUAGE_ALIASES.get(
        language.lower().replace("-", "_"), language.replace("-", "_")
    )


def star_names(data: dict) -> dict[int, str]:
    """HIP → 中國星名（同 HIP 有多個譯名時取第一筆）。"""
    return {
        int(key.split()[1]): entries[0]["native"]
        for key, entries in data["common_names"].items()
        if key.startswith("HIP ") and entries
    }


def asterism_hips(data: dict) -> set[int]:
    """所有星官連線端點的 HIP 編號（不含 DSO 端點）。

    用來把 `plot_star_names()` 限縮在星官端點星上；若不限縮，
    3,053 個星名會糊成一片。
    """
    hips = set()
    for con in data["constellations"]:
        for line in con["lines"]:
            hips.update(_hip_of(value) for value in line)
    return {hip for hip in hips if hip is not None}


def asterism_count(data: dict) -> int:
    """資料裡的星官總數（含三垣與增官）。"""
    return len(data["constellations"])


def plot_asterisms(
    p,
    data: dict,
    line_style: dict | None = None,
    label_style: dict | None = None,
    label: bool = True,
    pronunciation: bool = False,
    collision_handler: CollisionHandler | None = None,
) -> int:
    """繪製全部中國星官的連線與名稱。

    Args:
        p: 目標 starplot 圖
        data: [load][chinese_stellarium.load] 的返回值
        line_style: 套用到 `p.line()` 的 style dict（巢狀 `{"line": {...}}`）
        label_style: 套用到 `p.text()` 的 style dict（顏色欄位是 `fill`）
        label: 是否繪製星官名稱
        pronunciation: 名稱後附加拼音，例：「昴宿 (Mao Xiu)」
        collision_handler: 名稱標籤的碰撞策略，預設 [ALWAYS_PLOT][chinese_stellarium.ALWAYS_PLOT]

    Returns:
        實際繪製的星官數量（連線全部解析失敗的星官會跳過）
    """
    line_style = line_style or {
        "line": {"stroke": "#7fb3d5", "width": 2, "opacity": 0.9}
    }
    label_style = label_style or {"font_size": 30, "fill": "#a8c8e8"}
    handler = collision_handler or ALWAYS_PLOT

    drawn = 0
    for con in data["constellations"]:
        points_of_lines = []
        for line in con["lines"]:
            pts = [pt for pt in (_resolve(value) for value in line) if pt is not None]
            if len(pts) >= 2:
                points_of_lines.append(pts)
                p.line(coordinates=pts, style=line_style)

        if not points_of_lines:
            continue

        drawn += 1
        if label:
            flat = [pt for pts in points_of_lines for pt in pts]
            ra, dec = _centroid(flat)
            name = con["common_name"]["native"]
            if pronunciation:
                name = f"{name} ({con['common_name']['pronounce']})"
            p.text(
                text=name, ra=ra, dec=dec, style=label_style, collision_handler=handler
            )

    return drawn


def plot_star_names(
    p,
    data: dict,
    style: dict | None = None,
    restrict_hips: Iterable[int] | None = None,
    max_names: int | None = None,
    collision_handler: CollisionHandler | None = None,
) -> int:
    """替圖中已繪製的星星加上中國星名。

    星星必須先畫過（`p.stars(...)`），這裡讀 `p.objects.stars` 取得座標。

    Args:
        p: 目標 starplot 圖
        data: [load][chinese_stellarium.load] 的返回值
        style: `p.text()` 的 style dict
        restrict_hips: 只標這些 HIP，通常傳 [asterism_hips][chinese_stellarium.asterism_hips]
        max_names: 星名數量上限（依星表順序，非亮度排序）
        collision_handler: 碰撞策略。大量星名建議
            [SPARSE_NAMES][chinese_stellarium.SPARSE_NAMES]（會避讓、可能少畫幾個）

    Returns:
        送出給 `p.text()` 的星名數量。注意 starplot 可能因碰撞而少畫，
        這個數字是「嘗試次數」，不等於圖上實際可見的標籤數。
    """
    style = style or {"font_size": 24, "fill": "#d8d8d8"}
    handler = collision_handler or ALWAYS_PLOT
    allowed = set(restrict_hips) if restrict_hips is not None else None
    names = star_names(data)

    count = 0
    for star in p.objects.stars:
        if allowed is not None and star.hip not in allowed:
            continue
        native = names.get(star.hip)
        if not native:
            continue
        p.text(
            text=native,
            ra=star.ra,
            dec=star.dec,
            style=style,
            collision_handler=handler,
        )
        count += 1
        if max_names and count >= max_names:
            break
    return count


def _hip_of(value) -> int | None:
    """Stellarium 端點值 → HIP 編號；DSO 端點或無法解析時回傳 None。"""
    text = str(value).replace("HIP", "").strip()
    return int(text) if text.lstrip("-").isdigit() else None


def _star_coord(hip: int) -> tuple[float, float] | None:
    if hip not in _star_cache:
        _star_cache[hip] = Star.get(hip=hip)
    star = _star_cache[hip]
    return (star.ra, star.dec) if star else None


def _resolve(value) -> tuple[float, float] | None:
    """Stellarium 端點（HIP 整數或 `"DSO:NGCxxxx"`）→ (ra, dec)。"""
    text = str(value)
    if text.upper().startswith("DSO:"):
        ngc = text.split(":", 1)[1].upper().replace("NGC", "")
        if ngc not in _dso_cache:
            dso = DSO.get(ngc=ngc)
            _dso_cache[ngc] = (dso.ra, dso.dec) if dso else None
        return _dso_cache[ngc]

    hip = _hip_of(text)
    return _star_coord(hip) if hip is not None else None


def _centroid(coords: list[tuple[float, float]]) -> tuple[float, float]:
    """星官幾何中心（用圓形平均處理 RA 跨 0/360 的情形）。"""
    cos = sum(math.cos(math.radians(ra)) for ra, _ in coords)
    sin = sum(math.sin(math.radians(ra)) for ra, _ in coords)
    mean_ra = math.degrees(math.atan2(sin, cos)) % 360
    mean_dec = sum(dec for _, dec in coords) / len(coords)
    return mean_ra, mean_dec
