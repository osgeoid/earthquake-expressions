"""Measure what Chapter 10 says: earthquakes against provinces, plate boundaries and the Slab2 model.

  python-qgis.bat qgis/check_ch10.py

Loads sample-data/earthquakes.csv with the layer filter of Chapter 5, the layers provinces and plate_steps of
indonesia.gpkg and slab2_depth.tif into a project, evaluates the overlay, aggregate and raster expressions of the
chapter on every earthquake (with timings), measures the distances on the WGS 84 ellipsoid, and compares
overlay_nearest with the Processing algorithm Join attributes by nearest. The numbers are in the ledger.
"""
import collections
import sys
import time
from pathlib import Path

from qgis.core import (QgsApplication, QgsCoordinateReferenceSystem, QgsDistanceArea, QgsExpression,
                       QgsExpressionContext, QgsExpressionContextUtils, QgsFeatureRequest, QgsPointXY, QgsProject,
                       QgsRasterLayer, QgsVectorLayer)

ROOT = Path(__file__).resolve().parents[1]
URI = "?type=csv&detectTypes=yes&xField=longitude&yField=latitude&crs=EPSG:4326&geomType=point"
UTM = "'EPSG:' || (if($y < 0, 32700, 32600) + floor(($x + 180) / 6) + 1)"
PROVINCE = "array_first(overlay_within('provinces', \"wadmpr\", cache:=true))"
NEAREST = "overlay_nearest('plate_steps', $geometry, filter:=\"STEPCLASS\" = 'SUB')[0]"
SUB_KM = ("with_variable('utm', " + UTM + ",\n"
          "  length(transform(shortest_line($geometry, " + NEAREST + "), 'EPSG:4326', @utm)) / 1000)")
SLAB = "raster_value('slab2_depth', 1, $geometry)"
WHERE = ("CASE\n  WHEN " + SLAB + " IS NULL THEN NULL\n"
         "  WHEN \"depth\" < -" + SLAB + " - 20 THEN 'above the slab'\n"
         "  WHEN \"depth\" > -" + SLAB + " + 20 THEN 'below the slab surface'\n"
         "  ELSE 'at the slab surface'\nEND")
IDS = {"2004 M9.1": "official20041226005853450_30", "Lombok M6.9": "us1000g3ub", "Lombok M6.4 foreshock": "us2000ggbs",
       "Pundong M6.3": "usp000ej1c", "deepest M6+": "iscgem17294667"}

app = QgsApplication([], False)
app.initQgis()
sys.path.append(str(Path(QgsApplication.pkgDataPath()) / "python" / "plugins"))
import processing  # noqa: E402
from processing.core.Processing import Processing  # noqa: E402
Processing.initialize()
da = QgsDistanceArea()
da.setSourceCrs(QgsCoordinateReferenceSystem("EPSG:4326"), QgsProject.instance().transformContext())
da.setEllipsoid("EPSG:7030")


def values(layer, text, features=None):
    """Evaluate on every feature (or the given ones); return {id: value} and seconds taken."""
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(layer))
    e = QgsExpression(text)
    assert not e.hasParserError(), e.parserErrorString()
    e.prepare(context)
    out, t = {}, time.time()
    for f in features or layer.getFeatures():
        context.setFeature(f)
        v = e.evaluate(context)
        assert not e.hasEvalError(), e.evalErrorString()
        out[f["id"] if "id" in f.fields().names() else f["wadmpr"]] = v
    return out, time.time() - t


def main():
    gpkg = ROOT / "sample-data" / "indonesia.gpkg"
    eq = QgsVectorLayer((ROOT / "sample-data" / "earthquakes.csv").as_uri() + URI, "earthquakes", "delimitedtext")
    eq.setSubsetString('"longitude" >= 92')
    prov = QgsVectorLayer(f"{gpkg}|layername=provinces", "provinces", "ogr")
    steps = QgsVectorLayer(f"{gpkg}|layername=plate_steps", "plate_steps", "ogr")
    slab = QgsRasterLayer(str(ROOT / "sample-data" / "slab2_depth.tif"), "slab2_depth")
    for layer in (eq, prov, steps, slab):
        assert layer.isValid(), layer.name()
        QgsProject.instance().addMapLayer(layer)
    assert eq.featureCount() == 46804
    feats = {f["id"]: f for f in eq.getFeatures()}
    pick = lambda key: [feats[IDS[key]]]  # noqa: E731

    print("--- 1. province of each earthquake:", PROVINCE)
    province, t = values(eq, PROVINCE)
    named = {k: v for k, v in province.items() if v}
    print(f"   {len(named)} of {len(province)} in a province; {t:.1f} s for all")
    for key in IDS:
        print(f"   {key} ({IDS[key]}): {province[IDS[key]]!r}; place {feats[IDS[key]]['place']!r}")
    print("   overlay_within('provinces') on the 2004 M9.1:", values(eq, "overlay_within('provinces')", pick("2004 M9.1"))[0])
    indo = {k: "Indonesia" in (feats[k]["place"] or "") for k in feats}
    cross = collections.Counter((bool(province[k]), indo[k]) for k in feats)
    print("   (in a province, 'Indonesia' in place):", dict(cross))
    phil = collections.Counter(v for k, v in named.items() if "Philippines" in (feats[k]["place"] or ""))
    print("   in a province, 'Philippines' in place:", sum(phil.values()), dict(phil))

    t = time.time()
    m6, _ = values(eq, "\"mag\" >= 6 AND overlay_within('provinces', cache:=true)")
    print(f"   \"mag\" >= 6 AND overlay_within('provinces', cache:=true): {sum(bool(v) for v in m6.values())} true; {time.time() - t:.1f} s")
    print("   overlay_within('provinces', \"wadmpr\") on Lombok M6.9:", values(eq, "overlay_within('provinces', \"wadmpr\")", pick("Lombok M6.9"))[0],
          "| on 2004:", values(eq, "overlay_within('provinces', \"wadmpr\")", pick("2004 M9.1"))[0])
    eq.addExpressionField("""CASE WHEN "depth" IS NULL THEN 'unknown' WHEN "depth" <= 70 THEN 'shallow'
  WHEN "depth" <= 300 THEN 'intermediate' ELSE 'deep' END""", __import__("qgis.core", fromlist=["QgsField"]).QgsField("depth_class", __import__("qgis.PyQt.QtCore", fromlist=["QMetaType"]).QMetaType.Type.QString))
    feats.update({f["id"]: f for f in eq.getFeatures()})
    for text in ('count("id", group_by:="depth_class")', 'count("id", group_by:="depth_class", filter:="mag" >= 7)'):
        print(f"   {text} on the deepest M6+ (deep):", values(eq, text, pick("deepest M6+"))[0], "| on 2004 (shallow):", values(eq, text, pick("2004 M9.1"))[0])
    print("--- 2. per province")
    print("   count(\"id\", group_by:=province) on Lombok M6.9:",
          collections.Counter(province.values())[province[IDS["Lombok M6.9"]]])
    n, t = values(prov, "array_length(overlay_contains('earthquakes', \"id\"))")
    print(f"   array_length(overlay_contains('earthquakes', \"id\")): sum {sum(n.values())}; {t:.1f} s; top 5",
          sorted(n.items(), key=lambda kv: -kv[1])[:5], "| lowest 3", sorted(n.items(), key=lambda kv: kv[1])[:3])
    m, t = values(prov, "array_max(overlay_contains('earthquakes', \"mag\"))")
    print(f"   array_max(overlay_contains('earthquakes', \"mag\")): {t:.1f} s;", sorted(m.items(), key=lambda kv: -(kv[1] or 0))[:6])
    for name in ("Aceh", "Nusa Tenggara Barat", "Daerah Istimewa Yogyakarta"):
        print(f"   {name}: {n[name]} earthquakes, strongest M{m[name]}")
    a, _ = values(prov, "aggregate('earthquakes', 'max', \"mag\", filter:=within($geometry, geometry(@parent)))",
                  [f for f in prov.getFeatures() if f["wadmpr"] == "Nusa Tenggara Barat"])
    print("   aggregate('earthquakes','max',\"mag\", filter:=within($geometry, geometry(@parent))) for NTB:", a)

    print("--- 3. nearest subduction boundary:", NEAREST)
    plate, _ = values(eq, "overlay_nearest('plate_steps', \"PLATEBOUND\", filter:=\"STEPCLASS\" = 'SUB')[0]")
    print("   boundaries named:", collections.Counter(plate.values()).most_common(8))
    km, t = values(eq, SUB_KM)
    print(f"   UTM km for all: {t:.1f} s")
    deg, _ = values(eq, f"distance($geometry, {NEAREST})")
    ends, _ = values(eq, f"geom_to_wkt(shortest_line($geometry, {NEAREST}))")
    worst = 0
    for k, w in ends.items():
        pts = w.replace("LineString (", "").replace(")", "").split(",")
        (x1, y1), (x2, y2) = [tuple(map(float, p.split())) for p in pts]
        true = da.measureLine(QgsPointXY(x1, y1), QgsPointXY(x2, y2)) / 1000
        worst = max(worst, abs(true - km[k]))
    print(f"   UTM km against the ellipsoid: largest difference {worst:.3f} km")
    for key in IDS:
        print(f"   {key}: {plate[IDS[key]]}, {km[IDS[key]]:.1f} km, {deg[IDS[key]]:.4f} degrees")
    vals = sorted(km.values())
    for limit in (50, 100, 200, 300):
        print(f"   within {limit} km: {sum(v <= limit for v in vals)}")
    print(f"   median {vals[len(vals) // 2]:.1f} km, largest {vals[-1]:.1f} km")
    sub = QgsVectorLayer(f"{gpkg}|layername=plate_steps", "sub", "ogr")
    sub.setSubsetString("\"STEPCLASS\" = 'SUB'")
    t = time.time()
    joined = processing.run("native:joinbynearest", {"INPUT": eq, "INPUT_2": sub, "FIELDS_TO_COPY": ["SEQNUM", "PLATEBOUND"],
                                                      "DISCARD_NONMATCHING": False, "PREFIX": "", "NEIGHBORS": 1,
                                                      "OUTPUT": "memory:"})["OUTPUT"]
    alg = QgsApplication.processingRegistry().algorithmById("native:joinbynearest")
    print(f"   algorithm '{alg.displayName()}' in group '{alg.group()}'; parameters:",
          " | ".join(f"{p.name()}: '{p.description()}'" for p in alg.parameterDefinitions()))
    print(f"   Join attributes by nearest: {joined.featureCount()} features, {time.time() - t:.1f} s; fields",
          [f.name() for f in joined.fields()][-7:])
    seq, _ = values(eq, "overlay_nearest('plate_steps', \"SEQNUM\", filter:=\"STEPCLASS\" = 'SUB')[0]")
    diff, other = 0, 0
    for f in joined.getFeatures():
        diff = max(diff, abs(f["distance"] - deg[f["id"]]))
        other += f["SEQNUM"] != seq[f["id"]]
    print(f"   join distance against distance(): largest difference {diff:.2e} degrees; other step chosen for {other}")
    j = next(f for f in joined.getFeatures() if f["id"] == IDS["2004 M9.1"])
    print(f"   join on the 2004 M9.1: SEQNUM {j['SEQNUM']}, {j['PLATEBOUND']}, distance {j['distance']:.4f}; expression SEQNUM {seq[IDS['2004 M9.1']]}")

    print("--- 4. Slab2:", SLAB)
    depth, t = values(eq, SLAB)
    have = {k: v for k, v in depth.items() if v is not None}
    print(f"   {len(have)} with a value in band 1; {t:.1f} s; range {min(have.values()):.1f} to {max(have.values()):.1f}")
    where, t = values(eq, WHERE)
    print(f"   classes ({t:.1f} s):", collections.Counter(where.values()))
    for key in IDS:
        print(f"   {key}: depth {feats[IDS[key]]['depth']} km, slab {depth[IDS[key]]}, {where[IDS[key]]}")
    deep = [k for k in have if feats[k]["depth"] is not None and feats[k]["depth"] >= 300]
    print("   300 km or deeper with a slab value:", len(deep), collections.Counter(where[k] for k in deep))
    print("   nodata check: raster_value at 100 E, 5 N:", values(eq, "raster_value('slab2_depth', 1, make_point(100, 5))", pick("2004 M9.1"))[0])


main()
app.exitQgis()
