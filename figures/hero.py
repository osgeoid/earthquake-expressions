"""Hero image of the two home pages (en/index.qmd, id/index.qmd): every earthquake of the catalogue, from Sumatra to
Papua.

The events of `earthquakes.csv` with the filter of Chapter 5 ("longitude" >= 92), coloured by the depth classes of
Chapter 2 (shallow to 70 km, intermediate to 300 km, deep below) in the colours of the chapters, and sized by
magnitude with the curve of Chapter 6, scale_polynomial("mag", 4.5, 9.1, 1, 8, 2), largest drawn first so that small
events stay visible on top of them, as in Chapter 6. Under them the 38 provinces of `indonesia.gpkg` and the plate
boundary steps of PB2002 (`plate_steps`). Plate carree, longitude 88 to 146.5 E; the catalogue covers 92 to 143 E,
so its two edges fade into the sea instead of ending in a straight line.

Reads sample-data/ only: earthquakes.csv, indonesia.gpkg. Writes assets/hero/hero.webp, 1800 x 517 px like the hero
of the other OSGeo Indonesia tutorials, and prints the numbers the caption uses. Run from the repository root:
python figures/hero.py
"""
from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "sample-data"
OUT = ROOT / "assets" / "hero" / "hero.webp"
W, H = 1800, 517
SCALE = 2                                   # drawn at twice the size, then reduced
WEST, EAST = 88.0, 146.5
SOUTH = -11.2
NORTH = SOUTH + (EAST - WEST) * H / W       # same scale both ways (plate carree)
SEA, LAND, BORDER, PLATE = "#eef2f5", "#e6e1d3", "#ffffff", "#5a5a5a"
COLOURS = {"shallow": "#f2b134", "intermediate": "#d1495b", "deep": "#3d2c8d", "unknown": "#9a9a9a"}
MM = 1.7                                   # px of the final image per mm of the Chapter 6 symbol size

eq = pd.read_csv(DATA / "earthquakes.csv", usecols=["longitude", "latitude", "depth", "mag"])
eq = eq[eq["longitude"] >= 92]
eq["cls"] = np.select([eq["depth"].isna(), eq["depth"] <= 70, eq["depth"] <= 300],
                      ["unknown", "shallow", "intermediate"], "deep")
size_mm = 1 + (8 - 1) * ((eq["mag"].clip(4.5, 9.1) - 4.5) / (9.1 - 4.5)) ** 2
eq["px"] = size_mm * MM * SCALE
eq = eq.sort_values("mag", ascending=False)
inside = eq[(eq["latitude"] >= SOUTH) & (eq["latitude"] <= NORTH)]
print(f"extent {WEST} to {EAST} E, {SOUTH:.2f} to {NORTH:.2f}; events {len(eq)}, inside the strip {len(inside)}; "
      "per class " + ", ".join(f"{k} {v}" for k, v in eq["cls"].value_counts().items()))
print(f"largest: M{eq['mag'].max()} ; symbol {size_mm.min():.1f} to {size_mm.max():.1f} mm")

prov = gpd.read_file(DATA / "indonesia.gpkg", layer="provinces")
steps = gpd.read_file(DATA / "indonesia.gpkg", layer="plate_steps")

dpi = 100
fig = plt.figure(figsize=(W * SCALE / dpi, H * SCALE / dpi), dpi=dpi)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(WEST, EAST)
ax.set_ylim(SOUTH, NORTH)
ax.set_aspect("equal")
ax.axis("off")
fig.patch.set_facecolor(SEA)
prov.plot(ax=ax, color=LAND, edgecolor=BORDER, linewidth=0.5 * SCALE)
steps.plot(ax=ax, color=PLATE, linewidth=0.55 * SCALE, alpha=0.8)
pt = 72 / dpi                               # points per pixel
ax.scatter(eq["longitude"], eq["latitude"], s=(eq["px"] * pt) ** 2,
           c=eq["cls"].map(COLOURS), edgecolors="#ffffff", linewidths=0.06 * SCALE, alpha=0.9)

# fade the two edges of the catalogue into the sea
sea_rgb = np.array(matplotlib.colors.to_rgb(SEA))
for x0, x1, flip in ((WEST, 92.6, False), (142.4, EAST, True)):
    ramp = np.linspace(1, 0, 64) if not flip else np.linspace(0, 1, 64)
    rgba = np.zeros((1, 64, 4))
    rgba[..., :3] = sea_rgb
    rgba[..., 3] = ramp
    ax.imshow(rgba, extent=(x0, x1, SOUTH, NORTH), aspect="auto", zorder=5, interpolation="bilinear")
ax.set_xlim(WEST, EAST)
ax.set_ylim(SOUTH, NORTH)

tmp = OUT.with_suffix(".png")
OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(tmp, dpi=dpi, facecolor=SEA)
plt.close(fig)
img = Image.open(tmp).convert("RGB").resize((W, H), Image.LANCZOS)
img.save(OUT, "webp", quality=88, method=6)
tmp.unlink()
print(f"wrote {OUT.relative_to(ROOT)}: {img.size[0]} x {img.size[1]} px, {OUT.stat().st_size / 1024:.0f} kB")
