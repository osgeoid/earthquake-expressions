"""Make sample-data/slab2_depth.tif: the depth of the subducting slabs around Indonesia, one band per slab.

  python sample-data/make_slab2.py RAWDIR

Downloads the Slab2 depth grids (NetCDF, 0.05 degrees) of the six regions that reach into the box from ScienceBase into RAWDIR, and puts
them on one grid over the box of the catalogue, 92 to 143 E, 13 S to 8 N. Slabs overlap (the Molucca Sea has one
from each side), so they are not merged: band 1 is Sumatra-Java, band 2 Sulawesi, and so on (BANDS below). Depth
is in km and negative downwards, as Slab2 gives it; cells without a slab are NoData.

Source: Hayes, G., 2018, Slab2 - A Comprehensive Subduction Zone Geometry Model: U.S. Geological Survey data
release, https://doi.org/10.5066/F7PV6JNV (parent item https://www.sciencebase.gov/catalog/item/5aa1b00ee4b0b1c392e86467).
Needs Python with numpy, xarray (netCDF reading) and rasterio.
"""
import sys
import urllib.request
from pathlib import Path

import numpy as np
import rasterio
import xarray as xr
from rasterio.transform import from_origin

HERE = Path(__file__).resolve().parent
GET = "https://www.sciencebase.gov/catalog/file/get/"
BANDS = [  # code, region, ScienceBase file
    ("sum", "Sumatra-Java", "5aa41834e4b0b1c392eaaf3b?f=__disk__7d%2F3b%2Fc1%2F7d3bc19b33268c44047924713ef4a81a2667aba1"),
    ("sul", "Sulawesi", "5aa417cbe4b0b1c392eaaf38?f=__disk__68%2F7c%2F09%2F687c09db1bcd436a51a19a68d4d5b8a162058a5b"),
    ("hal", "Halmahera", "5aa3156fe4b0b1c392ea3f01?f=__disk__cc%2Fa6%2Fe6%2Fcca6e62d189af52006de207931bee55c59abb842"),
    ("phi", "Philippines", "5aa40a33e4b0b1c392eaaef4?f=__disk__be%2F8f%2Ffd%2Fbe8ffdcfc3efc1c9550a36a5b6c8bdbf823179bb"),
    ("cot", "Cotabato", "5aa314dae4b0b1c392ea3efe?f=__disk__c9%2F12%2F41%2Fc91241cf021e928a3e3835d5066c0573b90304ce"),
    ("png", "New Guinea", "5aa413f2e4b0b1c392eaaf2a?f=__disk__52%2F0c%2Fe3%2F520ce30ade72c83bcfc4ab11f49f6272b0550ea2"),
]
WEST, EAST, SOUTH, NORTH, STEP = 92.0, 143.0, -13.0, 8.0, 0.05
NODATA = -9999.0


def main() -> None:
    raw = Path(sys.argv[1])
    raw.mkdir(parents=True, exist_ok=True)
    # Slab2 gives values at grid nodes on whole multiples of 0.05 degrees; the cells of the output are centred
    # on those nodes, so no value is moved or interpolated.
    width, height = round((EAST - WEST) / STEP) + 1, round((NORTH - SOUTH) / STEP) + 1
    lon = np.round(WEST + STEP * np.arange(width), 4)
    lat = np.round(NORTH - STEP * np.arange(height), 4)
    stack = np.full((len(BANDS), height, width), NODATA, dtype="float32")
    for i, (code, region, path) in enumerate(BANDS):
        grd = raw / f"{code}_slab2_dep.grd"
        if not grd.exists():
            print("get", code)
            urllib.request.urlretrieve(GET + path, grd)
        ds = xr.open_dataset(grd)
        z = ds["z"].assign_coords(x=np.round(ds["x"].values, 4), y=np.round(ds["y"].values, 4))
        x = z["x"].values
        if x.max() > 180:                                          # Slab2 grids use 0 to 360 east
            z = z.assign_coords(x=np.where(x > 180, x - 360, x)).sortby("x")
        part = z.reindex(x=lon, y=lat, method="nearest", tolerance=STEP / 10).values
        inside = np.isfinite(part)
        stack[i][inside] = part[inside]
        print(f"band {i + 1} {code} ({region}): grid x {float(z.x.min()):.2f} to {float(z.x.max()):.2f}, "
              f"y {float(z.y.min()):.2f} to {float(z.y.max()):.2f}; cells in the box {int(inside.sum())}, "
              f"depth {np.nanmin(part):.0f} to {np.nanmax(part):.0f} km")
    out = HERE / "slab2_depth.tif"
    profile = dict(driver="GTiff", width=width, height=height, count=len(BANDS), dtype="float32", crs="EPSG:4326",
                   transform=from_origin(WEST - STEP / 2, NORTH + STEP / 2, STEP, STEP), nodata=NODATA,
                   compress="deflate", predictor=3)
    with rasterio.open(out, "w", **profile) as dst:
        dst.write(stack)
        for i, (code, region, _) in enumerate(BANDS):
            dst.set_band_description(i + 1, f"{code} {region}")
    print(f"{out.name}: {width} x {height} cells, {len(BANDS)} bands, {out.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
