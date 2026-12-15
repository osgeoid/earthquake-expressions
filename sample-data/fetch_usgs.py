"""Download the USGS earthquake catalogue (ComCat) for a box around Indonesia, and the Lombok 2018 sequence.

  python sample-data/fetch_usgs.py OUTDIR

1. The catalogue, as CSV: the box 92 to 143 E, 13 S to 8 N; 1900-01-01 to 2026-01-01 (UTC, end exclusive);
   magnitude 4.5 and above. The service returns at most 20,000 events per request, so the period is split in four.
2. The Lombok sequence, as GeoJSON: every event of any magnitude in 115.5 to 117.2 E, 9.2 to 7.8 S, from
   2018-07-01 to 2018-10-01.

The raw files go to OUTDIR (not the repository); sample-data/make_catalogue.py makes the tutorial's files from them.
Service: https://earthquake.usgs.gov/fdsnws/event/1/ (FDSN event web service, no key needed).
Plain Python, standard library only.
"""
import sys
import time
import urllib.request
from pathlib import Path

URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
BOX = "minlatitude=-13&maxlatitude=8&minlongitude=92&maxlongitude=143&minmagnitude=4.5&orderby=time-asc"
PERIODS = [("1900-01-01", "1990-01-01"), ("1990-01-01", "2005-01-01"),
           ("2005-01-01", "2015-01-01"), ("2015-01-01", "2026-01-01")]
LOMBOK = ("minlatitude=-9.2&maxlatitude=-7.8&minlongitude=115.5&maxlongitude=117.2"
          "&starttime=2018-07-01&endtime=2018-10-01&orderby=time-asc")


def get(url: str, target: Path) -> None:
    if target.exists():
        return
    print("get", url)
    with urllib.request.urlopen(url, timeout=600) as r:
        target.write_bytes(r.read())
    print(f"  {target.name}: {target.stat().st_size / 1e6:.1f} MB")
    time.sleep(2)


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for start, end in PERIODS:
        get(f"{URL}?format=csv&{BOX}&starttime={start}&endtime={end}", out / f"usgs_{start[:4]}_{end[:4]}.csv")
    get(f"{URL}?format=geojson&{LOMBOK}", out / "lombok_2018.geojson")


if __name__ == "__main__":
    main()
