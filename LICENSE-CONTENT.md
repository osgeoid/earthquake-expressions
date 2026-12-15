# Licence of the tutorial text and figures

The code in this repository (the code cells of the chapters, `tools/`, `assets/*.lua` and the other
scripts) is under the Mozilla Public License 2.0 in [`LICENSE`](LICENSE).

The text of the chapters and pages, and the figures they contain, are under the
**Creative Commons Attribution 4.0 International licence (CC BY 4.0)**: you may share and adapt them for
any purpose, provided you give appropriate credit, link to the licence and say whether you made changes.

- Summary: <https://creativecommons.org/licenses/by/4.0/>
- Full legal text: <https://creativecommons.org/licenses/by/4.0/legalcode>

Suggested credit: "From *Expressions in QGIS: Earthquakes in Indonesia* by Benny Istanto,
https://osgeo.id/earthquake-expressions/, CC BY 4.0."

The OSGeo Indonesia logo and emblem in `assets/brand/` and the fonts in `assets/fonts/` are not covered
by either licence: the fonts keep their own licences (the `OFL-*.txt` files next to them), and the logo
belongs to OSGeo Indonesia.

## Data in `sample-data/`

The data files keep the terms of their sources and are not covered by the two licences above.

`earthquakes.csv` and `lombok_2018.geojson` are taken unchanged from the earthquake catalogue of the U.S. Geological
Survey (ComCat), as it was on 15 December 2026 (ledger L1, L7). USGS data are in the U.S. public domain; credit:
U.S. Geological Survey (ledger L2).

The layer `provinces` of `indonesia.gpkg` is made from the administrative boundaries of Badan Informasi Geospasial
(BIG), release 2026-06-01, simplified to about 110 m as one coverage, so neighbouring provinces still meet edge to
edge (ledger L8). It may be used for **non-commercial purposes only**, with credit to BIG; this is the maintainer's
understanding of BIG's terms, because the service carries no written licence. The CC BY 4.0 licence of the text,
which also allows commercial use, does not extend to this layer. The boundaries are not a legal reference. For any
other use, get the data from BIG and ask BIG.

The layers `plates` and `plate_steps` of `indonesia.gpkg` are cut from the PB2002 model of Peter Bird (2003), in the
GeoJSON edition of Hugo Ahlenius, Nordpil, under the Open Data Commons Attribution License 1.0 (ledger L10). Credit:
Hugo Ahlenius, Nordpil and Peter Bird.

`slab2_depth.tif` is made from Slab2 of the U.S. Geological Survey (Hayes 2018, doi:10.5066/F7PV6JNV), in the U.S.
public domain (ledger L11).
