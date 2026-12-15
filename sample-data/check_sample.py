"""Measure the files in sample-data/: the numbers the ledger quotes about them.

  python sample-data/check_sample.py

Prints counts, missing values, classes and checks of earthquakes.csv, lombok_2018.geojson, indonesia.gpkg and
slab2_depth.tif. Independent of QGIS on purpose: the chapters reach the same numbers with expressions, and the
qgis/check_chNN.py scripts compare the two. Needs Python with pandas, geopandas and rasterio.
"""
import hashlib
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio

HERE = Path(__file__).resolve().parent
ZONES = {"WIB": "Asia/Jakarta", "WITA": "Asia/Makassar", "WIT": "Asia/Jayapura"}


def sha1(path: Path) -> str:
    return hashlib.sha1(path.read_bytes()).hexdigest()


def catalogue() -> pd.DataFrame:
    path = HERE / "earthquakes.csv"
    eq = pd.read_csv(path)
    eq["t"] = pd.to_datetime(eq.time, format="ISO8601", utc=True)
    print(f"== {path.name}: {len(eq)} rows, {len(eq.columns)} fields, {path.stat().st_size / 1e6:.2f} MB, sha1 {sha1(path)}")
    print("fields:", ", ".join(eq.columns[:-1]))
    print("first", eq.time.iloc[0], "| last", eq.time.iloc[-1], "| updated up to", eq.updated.max())
    print("type:", eq.type.value_counts().to_dict(), "| status:", eq.status.value_counts().to_dict())
    print("magType:", eq.magType.value_counts().to_dict())
    print("net:", eq.net.value_counts().to_dict())
    print("missing per field:", {c: int(n) for c, n in eq.isna().sum().items() if n})
    print("no depth:", eq.loc[eq.depth.isna(), ["time", "mag", "place"]].values.tolist())
    print("magnitude:", eq.mag.min(), "to", eq.mag.max(), "| classes",
          pd.cut(eq.mag, [4.5, 5, 6, 7, 8, 10], right=False).value_counts().sort_index().to_dict())
    outside = eq[~eq.longitude.between(92, 143) | ~eq.latitude.between(-13, 8)]
    print("outside the box of the query:", outside[["id", "net", "mag", "magType", "latitude", "longitude", "place"]].values.tolist())
    print("M7+:", int((eq.mag >= 7).sum()), "| M6.9 exactly:", int((eq.mag == 6.9).sum()))
    print("depth:", eq.depth.min(), "to", eq.depth.max(), "median", eq.depth.median(), "| classes (0-70, 70-300, 300+):",
          pd.cut(eq.depth, [-1, 70, 300, 1000]).value_counts().sort_index().tolist())
    print("per decade:", (eq.t.dt.year // 10 * 10).value_counts().sort_index().to_dict())
    print("largest:", eq.nlargest(8, "mag")[["time", "mag", "magType", "id", "place"]].values.tolist())
    print("place with 'Indonesia':", int(eq.place.str.contains("Indonesia").sum()),
          "| 'N km DIR of X':", int(eq.place.str.match(r"^\d+ km [NSEW]+ of ").sum()))
    return eq


def lombok() -> None:
    path = HERE / "lombok_2018.geojson"
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = [f["properties"] | {"z": f["geometry"]["coordinates"][2]} for f in data["features"]]
    lo = pd.DataFrame(rows)
    print(f"== {path.name}: {len(lo)} events, sha1 {sha1(path)}; properties: {', '.join(data['features'][0]['properties'])}")
    print("magnitude", lo.mag.min(), "to", lo.mag.max(), "| magType", lo.magType.value_counts().to_dict(),
          "| felt reports:", int(lo.felt.notna().sum()), "| alert", lo.alert.value_counts().to_dict())
    big = lo[lo.mag >= 5.8].sort_values("time")
    for r in big.itertuples():
        utc = pd.Timestamp(r.time, unit="ms", tz="UTC")
        local = utc.tz_convert(ZoneInfo(ZONES["WITA"]))
        print(f"  {r.code}: M{r.mag} {r.magType} depth {r.z} km | {utc:%Y-%m-%d %H:%M:%S} UTC = {local:%Y-%m-%d %H:%M:%S} WITA | {r.place}")


def indonesia(eq: pd.DataFrame) -> None:
    path = HERE / "indonesia.gpkg"
    print(f"== {path.name}: {path.stat().st_size / 1e6:.2f} MB")
    prov = gpd.read_file(path, layer="provinces")
    print(f"provinces: {len(prov)}; invalid {int((~prov.is_valid).sum())}")
    print("  ", prov[["kdppum", "wadmpr"]].values.tolist())
    plates = gpd.read_file(path, layer="plates")
    steps = gpd.read_file(path, layer="plate_steps")
    print("plates:", plates[["Code", "PlateName"]].values.tolist())
    print("plate_steps:", len(steps), "| classes", steps.STEPCLASS.value_counts().to_dict(),
          "| boundaries", steps.PLATEBOUND.nunique(), "| VELOCITYLE", steps.VELOCITYLE.min(), "to", steps.VELOCITYLE.max())

    points = gpd.GeoDataFrame(eq, geometry=gpd.points_from_xy(eq.longitude, eq.latitude), crs=4326)
    inside = gpd.sjoin(points, prov[["wadmpr", "geometry"]], predicate="within", how="left")
    on_land = inside.wadmpr.notna()
    print(f"events within a province: {int(on_land.sum())} of {len(eq)}; per province (top 8):",
          inside.wadmpr.value_counts().head(8).to_dict())
    mismatch = inside[on_land & ~inside.place.str.contains("Indonesia")]
    print(f"within a province but 'Indonesia' not in place: {len(mismatch)};",
          mismatch.place.value_counts().head(5).to_dict())


def slab2() -> None:
    path = HERE / "slab2_depth.tif"
    with rasterio.open(path) as src:
        print(f"== {path.name}: {src.width} x {src.height}, {src.count} bands, {src.crs}, cell {src.res}, "
              f"bounds {tuple(round(v, 3) for v in src.bounds)}, nodata {src.nodata}")
        for b in range(1, src.count + 1):
            a = src.read(b, masked=True)
            print(f"  band {b} '{src.descriptions[b - 1]}': {int(a.count())} cells, {a.min():.0f} to {a.max():.0f} km")
        stack = src.read(masked=True)
        print("  cells with two or more slabs:", int((stack.count(axis=0) >= 2).sum()))


def main() -> None:
    eq = catalogue()
    lombok()
    indonesia(eq)
    slab2()


if __name__ == "__main__":
    main()
