"""Measure what Chapter 12 says: project and layer variables, @map_scale, eval, and a map (key-value) in a project
variable that gives each province its time zone, and so each earthquake its local time.

  python-qgis.bat qgis/check_ch12.py

Loads sample-data/earthquakes.csv with the layer filter of Chapter 5 and the provinces of indonesia.gpkg into a
project, sets the variables of the chapter, and evaluates the expressions of the chapter on every feature. The
numbers are in the ledger.
"""
import collections
import json
import time
from pathlib import Path

from qgis.core import (QgsApplication, QgsExpression, QgsExpressionContext, QgsExpressionContextScope,
                       QgsExpressionContextUtils, QgsField, QgsMapSettings, QgsProject, QgsRectangle, QgsVectorLayer)
from qgis.PyQt.QtCore import QMetaType, QSize

ROOT = Path(__file__).resolve().parents[1]
URI = "?type=csv&detectTypes=yes&xField=longitude&yField=latitude&crs=EPSG:4326&geomType=point"
ZONES = {"1": "Asia/Jakarta", "2": "Asia/Jakarta", "3": "Asia/Jakarta", "5": "Asia/Makassar",
         "61": "Asia/Pontianak", "62": "Asia/Pontianak", "63": "Asia/Makassar", "64": "Asia/Makassar",
         "65": "Asia/Makassar", "7": "Asia/Makassar", "8": "Asia/Jayapura", "9": "Asia/Jayapura"}
ZONE = ("with_variable('zones', json_to_map(@province_zones),\n"
        "  coalesce(map_get(@zones, left(\"kdppum\", 2)), map_get(@zones, left(\"kdppum\", 1))))")
LOCAL = ("with_variable('zone', array_first(overlay_within('provinces', \"zone\", cache:=true)),\n"
         "  format_date(convert_timezone(\"time\", timezone_from_id(@zone)), 'd MMMM yyyy HH:mm t', 'id'))")
LABEL_IF = "\"mag\" >= @strong OR (\"mag\" >= 6 AND @map_scale < 3000000)"
IDS = {"2004 M9.1": "official20041226005853450_30", "Lombok M6.9": "us1000g3ub", "Lombok M6.4 foreshock": "us2000ggbs",
       "Pundong M6.3": "usp000ej1c", "deepest M6+": "iscgem17294667"}
WHOLE = QgsRectangle(90.5, -14.5, 144.5, 9.5)
LOMBOK = QgsRectangle(115.55, -8.95, 117.15, -7.95)

app = QgsApplication([], False)
app.initQgis()


def context_for(layer, extent=None):
    c = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(layer))
    if extent is not None:
        ms = QgsMapSettings()
        ms.setDestinationCrs(layer.crs())
        ms.setOutputSize(QSize(1100, 730))
        ms.setExtent(extent)
        c.appendScope(QgsExpressionContextUtils.mapSettingsScope(ms))
    return c


def values(layer, text, features=None, extent=None, key="id"):
    context = context_for(layer, extent)
    e = QgsExpression(text)
    assert not e.hasParserError(), e.parserErrorString()
    e.prepare(context)
    out, t = {}, time.time()
    for f in features or layer.getFeatures():
        context.setFeature(f)
        v = e.evaluate(context)
        assert not e.hasEvalError(), (text, e.evalErrorString())
        out[f[key]] = v
    return out, time.time() - t


def one(layer, text, feature, extent=None):
    return values(layer, text, [feature], extent)[0][feature["id"]]


def main():
    eq = QgsVectorLayer((ROOT / "sample-data" / "earthquakes.csv").as_uri() + URI, "earthquakes", "delimitedtext")
    eq.setSubsetString('"longitude" >= 92')
    prov = QgsVectorLayer(f"{ROOT / 'sample-data' / 'indonesia.gpkg'}|layername=provinces", "provinces", "ogr")
    for layer in (eq, prov):
        assert layer.isValid()
        QgsProject.instance().addMapLayer(layer)
    feats = {f["id"]: f for f in eq.getFeatures()}
    m69 = feats[IDS["Lombok M6.9"]]

    print("--- 1. variables")
    for text in ("@layer_name", "@layer_id IS NOT NULL", "@qgis_version", "@qgis_release_name", "@project_title",
                 "@project_crs", "@project_basename", "@map_scale", "@row_number", "@strong"):
        print(f"   {text} on earthquakes:", repr(one(eq, text, m69)))
    print("   @map_scale with map settings of the whole region (1100 x 730 px):", one(eq, "@map_scale", m69, WHOLE),
          "| Lombok:", one(eq, "@map_scale", m69, LOMBOK))

    print("--- 2. a project variable")
    QgsExpressionContextUtils.setProjectVariable(QgsProject.instance(), "strong", 7)
    for v in (7, 7.5, 8, "7"):
        QgsExpressionContextUtils.setProjectVariable(QgsProject.instance(), "strong", v)
        r, _ = values(eq, '"mag" >= @strong')
        print(f"   strong = {v!r}: \"mag\" >= @strong true for {sum(bool(x) for x in r.values())}; @strong is {one(eq, '@strong', m69)!r}")
    QgsExpressionContextUtils.setProjectVariable(QgsProject.instance(), "strong", "7")
    print("   project variables:", QgsProject.instance().customVariables())

    print("--- 3. a layer variable of the same name")
    QgsExpressionContextUtils.setLayerVariable(eq, "strong", "8")
    r, _ = values(eq, '"mag" >= @strong')
    print(f"   layer strong = 8, project strong = 7: true for {sum(bool(x) for x in r.values())} on earthquakes; on provinces @strong is {one(prov, '@strong', next(prov.getFeatures()) ) if False else values(prov, '@strong', key='wadmpr')[0]['Aceh']!r}")
    QgsExpressionContextUtils.setLayerVariables(eq, {})
    r, _ = values(eq, '"mag" >= @strong')
    print(f"   layer variable removed: true for {sum(bool(x) for x in r.values())}")

    print("--- 4. @map_scale:", LABEL_IF)
    for name, ext in (("whole region", WHOLE), ("Lombok", LOMBOK)):
        r, _ = values(eq, LABEL_IF, extent=ext)
        inside = [k for k, f in feats.items() if ext.contains(f.geometry().asPoint())]
        print(f"   {name}: scale {one(eq, '@map_scale', m69, ext):,.0f}; true for {sum(bool(x) for x in r.values())} of all; "
              f"in view {len(inside)} earthquakes, {sum(bool(r[k]) for k in inside)} true; M6.9 Lombok {r['us1000g3ub']}")
    print("   M6+ total:", sum(1 for f in feats.values() if f["mag"] >= 6), "| M7+:", sum(1 for f in feats.values() if f["mag"] >= 7))
    print("   without the map (no map scope), @map_scale is", repr(one(eq, "@map_scale", m69)), "and the condition:", one(eq, LABEL_IF, m69))

    print("--- 5. eval")
    QgsExpressionContextUtils.setProjectVariable(QgsProject.instance(), "rule", '"mag" >= @strong AND "depth" > 300')
    r, _ = values(eq, "eval(@rule)")
    print(f"   rule = {QgsProject.instance().customVariables()['rule']!r}: eval(@rule) true for {sum(bool(x) for x in r.values())}; "
          f"check {sum(1 for f in feats.values() if f['mag'] >= 7 and f['depth'] is not None and f['depth'] > 300)}")
    print("   @rule alone on one:", repr(one(eq, "@rule", m69)), "| eval('1 + 2'):", one(eq, "eval('1 + 2')", m69))

    print("--- 6. a map of time zones:", ZONE)
    text = json.dumps(ZONES)
    QgsExpressionContextUtils.setProjectVariable(QgsProject.instance(), "province_zones", text)
    print("   province_zones =", text)
    nt = [f for f in prov.getFeatures() if f["wadmpr"] == "Nusa Tenggara Barat"]
    for t in ("json_to_map(@province_zones)", "map_get(json_to_map(@province_zones), '5')", "map_get(json_to_map(@province_zones), '52')",
              "map_akeys(json_to_map(@province_zones))", "left(\"kdppum\", 2)", "map('5', 'Asia/Makassar')['5']",
              "timezone_id(timezone_from_id('Asia/Pontianak'))"):
        print(f"   {t} on NTB:", repr(values(prov, t, nt, key="wadmpr")[0]["Nusa Tenggara Barat"]))
    zone, _ = values(prov, ZONE, key="wadmpr")
    print("   zone per province:", zone)
    print("   provinces per zone:", collections.Counter(zone.values()).most_common())
    prov.addExpressionField(ZONE, QgsField("zone", QMetaType.Type.QString))
    for z in ("Asia/Jakarta", "Asia/Pontianak", "Asia/Makassar", "Asia/Jayapura"):
        print(f"   {z}: abbreviation", repr(one(eq, f"format_date(convert_timezone(\"time\", timezone_from_id('{z}')), 't')", m69)))

    print("--- 7. local time of each earthquake:", LOCAL)
    local, t = values(eq, LOCAL)
    print(f"   {t:.1f} s; with a local time: {sum(v is not None for v in local.values())}")
    for k in IDS:
        print(f"   {k}: {local[IDS[k]]!r}; UTC {feats[IDS[k]]['time'].toString('yyyy-MM-dd HH:mm t')}")
    zones, _ = values(eq, "array_first(overlay_within('provinces', \"zone\", cache:=true))")
    print("   earthquakes per zone:", collections.Counter(zones.values()).most_common())
    plain = values(eq, LOCAL.replace(", 'id'))", "))"), [m69])[0]
    print("   without 'id' on the M6.9:", plain)
    abbr = collections.Counter((v or "").split(" ")[-1] if v else None for v in local.values())
    print("   abbreviations:", abbr.most_common())
    # a date that changes: local date differs from UTC date
    ld, _ = values(eq, "with_variable('zone', array_first(overlay_within('provinces', \"zone\", cache:=true)), "
                       "to_date(convert_timezone(\"time\", timezone_from_id(@zone))) <> to_date(convert_timezone(\"time\", timezone_from_id('UTC'))))")
    diff = sum(1 for v in ld.values() if v)
    print("   local date differs from the UTC date:", diff)


main()
app.exitQgis()
