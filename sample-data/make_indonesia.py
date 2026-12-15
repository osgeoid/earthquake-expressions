"""Make sample-data/indonesia.gpkg: the provinces of Indonesia and the tectonic plates around them.

  python sample-data/make_indonesia.py PROVINCES PB2002DIR

Layers, all in EPSG:4326:

- provinces: the 38 provinces of BIG, release 2026-06-01, from PROVINCES, the file
  big/standardized/bataswilayah_provinsi_20260601_std.parquet of the idn-bnd repository (Benny Istanto). There the
  provinces are merged from BIG's kab/kota polygons with a coverage union, so neighbours share their edges exactly
  (a valid polygon coverage, 50 million vertices). Here the coverage is simplified as a whole with
  shapely.coverage_simplify, tolerance 0.001 degrees (about 110 m): each shared edge is simplified once, for both
  sides, so no gaps or overlaps appear between provinces. Fields: `wadmpr` (name) and `kdppum` (Kemendagri code),
  BIG's WADMPR and KDPPUM.
- plates: the PB2002 plates (Bird 2003) cut to the box of the catalogue, 92 to 143 E, 13 S to 8 N.
- plate_steps: the PB2002 boundary steps cut to the same box, with Bird's fields (`PLATEBOUND`, `STEPCLASS`,
  `VELOCITYLE` and the others), as in the GeoJSON of github.com/fraxen/tectonicplates.

PB2002DIR holds PB2002_plates.json and PB2002_steps.json from github.com/fraxen/tectonicplates, commit
339b0c56563c118307b1f4542703047f5f698fae (2014-10-06), folder GeoJSON/. Licence ODC-By 1.0: credit Hugo Ahlenius,
Nordpil and Peter Bird. Needs Python with geopandas, pyarrow and shapely 2.1 or later (GEOS 3.12 or later), as in
the `climate` environment of miniforge; the simplification takes about six minutes.
"""
import shutil
import sys
import tempfile
from pathlib import Path

import geopandas as gpd
import shapely
from shapely.geometry import box

HERE = Path(__file__).resolve().parent
BOX = box(92, -13, 143, 8)
TOLERANCE = 0.001                                  # degrees, about 110 m


def main() -> None:
    source, pb = Path(sys.argv[1]), Path(sys.argv[2])
    out = HERE / "indonesia.gpkg"
    work = Path(tempfile.mkdtemp()) / out.name      # write outside OneDrive, then move: OneDrive locks a half-written GPKG

    big = gpd.read_parquet(source, columns=["KDPPUM", "WADMPR", "src_ver", "geometry"])
    assert len(big) == 38 and big.KDPPUM.is_unique and (big.src_ver == "BIG 2026-06-01").all()
    assert shapely.coverage_is_valid(big.geometry.values), "the source is not a clean coverage"
    simple = shapely.coverage_simplify(big.geometry.values, TOLERANCE, simplify_boundary=True)
    assert shapely.coverage_is_valid(simple) and shapely.is_valid(simple).all()
    provinces = gpd.GeoDataFrame({"wadmpr": big.WADMPR, "kdppum": big.KDPPUM}, geometry=simple, crs=big.crs)
    provinces["geometry"] = provinces.geometry.map(lambda g: g if g.geom_type == "MultiPolygon" else shapely.MultiPolygon([g]))
    provinces = provinces.sort_values("kdppum").to_crs(4326)
    provinces.to_file(work, layer="provinces", driver="GPKG")
    n = int(shapely.get_num_coordinates(big.geometry.values).sum())
    m = int(shapely.get_num_coordinates(provinces.geometry.values).sum())
    print(f"provinces: {len(provinces)}, coverage simplified at {TOLERANCE} degrees: {n:,} vertices to {m:,}")

    plates = gpd.read_file(pb / "PB2002_plates.json")
    plates = plates[plates.intersects(BOX)].copy()
    plates["geometry"] = plates.geometry.intersection(BOX)
    plates[["Code", "PlateName", "geometry"]].to_file(work, layer="plates", driver="GPKG")
    print(f"plates: {len(plates)}: {', '.join(plates.Code)}")

    steps = gpd.read_file(pb / "PB2002_steps.json")
    steps = steps[steps.within(BOX)].drop(columns=["LAYER"], errors="ignore")
    steps.to_file(work, layer="plate_steps", driver="GPKG")
    print(f"plate_steps: {len(steps)}; classes {steps.STEPCLASS.value_counts().to_dict()}")
    shutil.move(str(work), str(out))
    print(f"{out.name}: {out.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
