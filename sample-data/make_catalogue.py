"""Make sample-data/earthquakes.csv and sample-data/lombok_2018.geojson from the raw USGS files.

  python sample-data/make_catalogue.py RAWDIR

RAWDIR holds the files of sample-data/fetch_usgs.py. The four CSV parts are joined into one file with one header
line; nothing else is changed, so the reader meets the catalogue exactly as USGS writes it (times in UTC with a
Z, empty cells for missing values). The Lombok GeoJSON is copied as it is, with a newline at the end.
Plain Python, standard library only.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARTS = ["usgs_1900_1990.csv", "usgs_1990_2005.csv", "usgs_2005_2015.csv", "usgs_2015_2026.csv"]


def main() -> None:
    raw = Path(sys.argv[1])
    header, rows = None, []
    for name in PARTS:
        lines = (raw / name).read_text(encoding="utf-8").splitlines()
        assert header in (None, lines[0]), f"{name}: another header"
        header = lines[0]
        rows += [line for line in lines[1:] if line]
    ids = [r.split(",")[11] for r in rows]
    assert len(ids) == len(set(ids)), "an event is in two parts"
    out = HERE / "earthquakes.csv"
    out.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8", newline="\n")
    print(f"{out.name}: {len(rows)} events, {out.stat().st_size / 1e6:.2f} MB")

    text = (raw / "lombok_2018.geojson").read_text(encoding="utf-8").rstrip() + "\n"
    out = HERE / "lombok_2018.geojson"
    out.write_text(text, encoding="utf-8", newline="\n")
    print(f"{out.name}: {out.stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
