"""Measure what Chapter 8 says: geometries made by expressions, and how long their kilometres really are.

  python-qgis.bat qgis/check_ch08.py

Loads sample-data/earthquakes.csv with the layer filter of Chapter 5, evaluates the geometry generator expressions
of the chapter on chosen earthquakes, and measures the results on the WGS 84 ellipsoid with QgsDistanceArea. The
numbers are in the ledger.
"""
import math
from pathlib import Path

from qgis.core import (QgsApplication, QgsCoordinateReferenceSystem, QgsDistanceArea, QgsExpression,
                       QgsExpressionContext, QgsExpressionContextUtils, QgsFeatureRequest, QgsGeometry, QgsPointXY,
                       QgsProject, QgsVectorLayer)

ROOT = Path(__file__).resolve().parents[1]
URI = "?type=csv&detectTypes=yes&xField=longitude&yField=latitude&crs=EPSG:4326&geomType=point"
UTM = "'EPSG:' || (if($y < 0, 32700, 32600) + floor(($x + 180) / 6) + 1)"
RING = ("with_variable('utm', " + UTM + ",\n"
        "  transform(buffer(transform($geometry, 'EPSG:4326', @utm), 100000), @utm, 'EPSG:4326'))")
STICK = ("with_variable('utm', " + UTM + ",\n"
         "  transform(make_line(transform($geometry, 'EPSG:4326', @utm),\n"
         "                      translate(transform($geometry, 'EPSG:4326', @utm), 0, -\"depth\" * 1000)),\n"
         "            @utm, 'EPSG:4326'))")
EXPRESSIONS = {
    "degrees 1": "buffer($geometry, 1)",
    "degrees 100000": "buffer($geometry, 100000)",
    "mercator": "transform(buffer(transform($geometry, 'EPSG:4326', 'EPSG:3857'), 100000), 'EPSG:3857', 'EPSG:4326')",
    "utm": RING,
}
IDS = {"2004 Sumatra": "official20041226005853450_30", "Lombok M6.9": "us1000g3ub"}

app = QgsApplication([], False)
app.initQgis()
da = QgsDistanceArea()
da.setSourceCrs(QgsCoordinateReferenceSystem("EPSG:4326"), QgsProject.instance().transformContext())
da.setEllipsoid("EPSG:7030")                    # WGS 84


def evaluate(layer, feature, text):
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(layer))
    context.setFeature(feature)
    e = QgsExpression(text)
    assert not e.hasParserError(), e.parserErrorString()
    v = e.evaluate(context)
    return f"ERROR {e.evalErrorString()}" if e.hasEvalError() else v


def radii(centre, geometry):
    """Ellipsoidal distance in km from the centre to every vertex of the ring."""
    c = QgsPointXY(centre.asPoint())
    d = [da.measureLine(c, QgsPointXY(v)) / 1000 for v in geometry.vertices()]
    return min(d), max(d), len(d)


def main():
    eq = QgsVectorLayer((ROOT / "sample-data" / "earthquakes.csv").as_uri() + URI, "earthquakes", "delimitedtext")
    eq.setSubsetString('"longitude" >= 92')
    assert eq.featureCount() == 46804
    print("ellipsoid", da.ellipsoid(), "| 1 degree of latitude at 0 N:",
          round(da.measureLine(QgsPointXY(110, 0), QgsPointXY(110, 1)) / 1000, 2), "km; of longitude at 0, 8.3 S, 11 S:",
          [round(da.measureLine(QgsPointXY(110, -lat), QgsPointXY(111, -lat)) / 1000, 2) for lat in (0, 8.3, 11)])
    for name, fid in IDS.items():
        f = next(eq.getFeatures(QgsFeatureRequest(QgsExpression(f"\"id\" = '{fid}'"))))
        g = f.geometry()
        print(f"== {name}: {fid}, x {g.asPoint().x()}, y {g.asPoint().y()}, depth {f['depth']}, M{f['mag']}")
        print("   UTM:", evaluate(eq, f, UTM), "| $geometry and @geometry:", evaluate(eq, f, "geom_to_wkt($geometry)"),
              evaluate(eq, f, "geom_to_wkt(@geometry)"))
        for label, text in EXPRESSIONS.items():
            ring = evaluate(eq, f, text)
            if isinstance(ring, str):
                print(f"   {label}: {ring}")
                continue
            box = ring.boundingBox()
            lo, hi, n = radii(g, ring)
            print(f"   {label:14} box {box.width():.4f} x {box.height():.4f} degrees; radius on the ellipsoid {lo:.2f} to "
                  f"{hi:.2f} km over {n} vertices; area {da.measureArea(ring) / 1e6:,.0f} km2 (circle of 100 km: "
                  f"{math.pi * 100 ** 2:,.0f})")
        stick = evaluate(eq, f, STICK)
        print(f"   stick: {stick.asWkt(3) if not isinstance(stick, str) else stick}; length on the ellipsoid "
              f"{da.measureLength(stick) / 1000:.2f} km" if not isinstance(stick, str) else stick)

    # rings for all the M7+, and the worst radius error
    worst = (0, None)
    request = QgsFeatureRequest(QgsExpression('"mag" >= 7'))
    n = 0
    for f in eq.getFeatures(request):
        lo, hi, _ = radii(f.geometry(), evaluate(eq, f, RING))
        n += 1
        err = max(abs(lo - 100), abs(hi - 100))
        if err > worst[0]:
            worst = (err, f["id"], lo, hi, evaluate(eq, f, UTM))
    print(f"UTM rings for the {n} M7+: largest error {worst[0]:.3f} km at {worst[1]} ({worst[2]:.3f} to {worst[3]:.3f} km, {worst[4]})")
    zones = {}
    for f in eq.getFeatures(request):
        z = evaluate(eq, f, UTM)
        zones[z] = zones.get(z, 0) + 1
    print("UTM zones of the M7+:", dict(sorted(zones.items())))
    for code in ("EPSG:32646", "EPSG:32654", "EPSG:32750", "EPSG:32754", "EPSG:3857"):
        crs = QgsCoordinateReferenceSystem(code)
        b = crs.bounds()
        print(f"{code}: '{crs.description()}', units {crs.mapUnits().name}, area of use {b.xMinimum():g} to {b.xMaximum():g} E, "
              f"{b.yMinimum():g} to {b.yMaximum():g} N")
    deep = next(eq.getFeatures(QgsFeatureRequest(QgsExpression('"mag" >= 6 AND "depth" IS NOT NULL')).addOrderBy('"depth"', False).setLimit(1)))
    stick = evaluate(eq, deep, STICK)
    print(f"deepest M6+: {deep['id']} depth {deep['depth']} km at {deep.geometry().asPoint().y():.3f}; stick length "
          f"{da.measureLength(stick) / 1000:.2f} km, ends at latitude {stick.vertexAt(1).y():.3f}")
    print("M6+ with depth:", sum(1 for _ in eq.getFeatures(QgsFeatureRequest(QgsExpression('"mag" >= 6 AND "depth" IS NOT NULL')))))


main()
app.exitQgis()
