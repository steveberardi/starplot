# Chinese Asterisms (Stellarium `chinese`) overlay

Overlays the [Stellarium](https://stellarium.org/) `chinese` culture package
(Three Enclosures, Twenty-Eight Mansions and the rest of the Chinese asterisms)
onto star charts produced with [starplot](https://starplot.org), without touching
the starplot core.

## Files

| File | Description |
| --- | --- |
| `examples/chinese_stellarium.py` | Reusable module: load the data, draw asterism lines and names, draw Chinese star names |
| `examples/chinese_asterisms.py` | Comparison chart: IAU constellation lines + Chinese asterisms (gold) in one image |
| `examples/chinese_asterisms_only.py` | Chinese-only chart: no IAU lines, no Western star names |
| `data/raw/chinese/index.zh_TW.json` | Traditional Chinese data (Stellarium `chinese` culture package) |
| `data/raw/chinese/zh_CN/index.zh_CN.json` | Simplified Chinese data |

![chinese_asterisms](.\preview\starchart_test_chinese.png)
![chinese_asterisms_only](.\preview\starchart_test_chinese_only.png)

## Data size and compatibility

* **318 asterisms**: line endpoints are HIP numbers — 1,403 unique HIP stars, of
  which only 2 are missing from starplot's Big Star Catalog (they are skipped
  automatically).
* 3 endpoints are deep-sky objects (e.g. M45, the Pleiades), written as strings
  such as `"DSO:NGC6405"` and resolved with `starplot.DSO.get(ngc=...)`.
* **3,053 Chinese star names** (`common_names`, keys shaped like `"HIP 17499"`).

## Quick start

```python
import chinese_stellarium as cn

data = cn.load(language="zh_TW")    # or "zh_CN" for simplified Chinese

# 1) asterism lines + asterism names (names are always drawn by default)
asterisms = cn.plot_asterisms(p, data)

# 2) Chinese star names, limited to asterism endpoint stars, avoiding each other
names = cn.plot_star_names(
    p,
    data,
    restrict_hips=cn.asterism_hips(data),
    collision_handler=cn.SPARSE_NAMES,
)
```

### API

| Function | Description |
| --- | --- |
| `load(language="zh_TW")` | Load the Stellarium index JSON (`zh_TW` / `zh_CN`; `tw` / `cn` also accepted) |
| `plot_asterisms(p, data, line_style, label_style, label, pronunciation, collision_handler)` | Draw asterism lines and names; returns the number of asterisms actually drawn |
| `plot_star_names(p, data, style, restrict_hips, max_names, collision_handler)` | Add Chinese star names to already-drawn stars; returns the number of names submitted |
| `asterism_hips(data)` | Set of HIP numbers of all asterism endpoint stars (DSO endpoints excluded) |
| `star_names(data)` | HIP → Chinese star name mapping |
| `asterism_count(data)` | Total number of asterisms in the data set |

Styling follows starplot's style dicts: lines are nested `{"line": {...}}`, and
the text colour key is `fill` (the old `font_color` no longer exists).

## Label collisions (important)

starplot's `p.text()` performs a collision check and **silently skips** a label
when it cannot find a position that is free of other labels, markers and lines.
In dense regions the whole asterism name disappears — 昴宿 (Mao Xiu, the
Pleiades) sits between 畢宿, 卷舌 and 天讒, so its name vanished. The module
ships two presets:

* `ALWAYS_PLOT` (default for asterism names): every collision is allowed and
  `plot_on_fail=True`, so the name is guaranteed to appear.
* `SPARSE_NAMES` (recommended for star names): labels may overlap stars and
  lines but never each other; if no free spot is found the label is dropped,
  which keeps the sky readable.

Note that the value returned by `plot_star_names()` is the number of labels
*sent* to `p.text()`, not the number visible on the image. To count what was
really drawn, export SVG and count the `<text>` nodes.

## Other gotchas

* **Font**: a CJK font is required, e.g. `style.base.font_name = "Noto Sans TC"`.
* **PNG export needs cairo**: on Windows, `no library called "cairo-2" was found`
  means the directory containing `libcairo-2.dll` is missing from `PATH`
  (e.g. `C:\Program Files\Inkscape\bin`). That directory may also contain its own
  `python.exe`, which shadows your interpreter — call Python by absolute path.
  Exporting `.svg` needs no cairo at all.
* **Name density**: all 3,053 star names would turn the chart into mush, so the
  examples limit names to asterism endpoint stars with `restrict_hips` and use
  `SPARSE_NAMES`. For a sparser sky, tighten `p.stars(where=[_.magnitude < 3.5], ...)`
  or pass `max_names`.
* **Simplified Chinese**: `cn.load(language="zh_CN")` together with
  `settings.language = "zh-CN"`.

## License and attribution

The JSON under `data/raw/chinese/` is taken verbatim from Stellarium's `chinese`
culture package (unmodified, only renamed to the `zh_TW` / `zh_CN` convention).
It remains under the Stellarium project's licence; it is used here as a data
source and is not re-licensed.

## Running the examples

```powershell
python examples/chinese_asterisms.py        # → examples/chinese_asterisms.png
python examples/chinese_asterisms_only.py   # → examples/chinese_asterisms_only.png
# expected stdout: 星官 312 個、星名 601 個
```
