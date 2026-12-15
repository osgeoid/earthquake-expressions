"""Measure what Chapter 1 says: how QGIS reads the catalogue, and what the first expressions return.

  python-qgis.bat qgis/check_ch01.py

Loads sample-data/earthquakes.csv the way the chapter does (Delimited Text, field types detected, points from
longitude and latitude), then prints the field types, the first feature, the values of magType, and how many
features each filter of the chapter keeps. The numbers are in the ledger.
"""
from pathlib import Path

from qgis.core import (QgsApplication, QgsExpression, QgsExpressionContext, QgsExpressionContextUtils,
                       QgsFeatureRequest, QgsVectorLayer)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "sample-data"
URI = "?type=csv&detectTypes=yes&xField=longitude&yField=latitude&crs=EPSG:4326&geomType=point"
app = QgsApplication([], False)
app.initQgis()


def count(layer, expression):
    request = QgsFeatureRequest(QgsExpression(expression)).setNoAttributes().setFlags(QgsFeatureRequest.Flag.NoGeometry)
    return sum(1 for _ in layer.getFeatures(request))


def main():
    eq = QgsVectorLayer((DATA / "earthquakes.csv").as_uri() + URI, "earthquakes", "delimitedtext")
    assert eq.isValid()
    print(f"earthquakes: {eq.featureCount()} features, {eq.fields().count()} fields, CRS {eq.crs().authid()}")
    print("  " + " | ".join(f"{f.name()} {f.typeName()}" for f in eq.fields()))

    first = next(eq.getFeatures())
    print("first feature:", {f.name(): first[f.name()] for f in eq.fields() if f.name() in
                             ("time", "latitude", "longitude", "depth", "mag", "magType", "net", "id", "place")})
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(eq))
    context.setFeature(first)
    for text in ('"mag"', "'mag'", '"mag" + 1', '"depth"', '"depth" + 1', '"depth" * 1000', '"depth" IS NULL',
                 '"depth" = NULL', '"depth" > 300', 'NULL + 1', "'NULL'", "coalesce(\"depth\", 'unknown')",
                 "coalesce(\"nst\", \"magNst\", 0)", '"depth" IS NOT NULL', "\"mag\" * 2", "mag", "\"Mag\""):
        e = QgsExpression(text)
        value = e.evaluate(context)
        print(f"  {text:38} -> {value!r}" + (f"   [error: {e.parserErrorString() or e.evalErrorString()}]"
                                               if e.hasParserError() or e.hasEvalError() else ""))

    values = sorted(eq.uniqueValues(eq.fields().indexOf("magType")))
    print(f"magType: {len(values)} values: {values}")
    print("  first five values of place, as Fields and Values > All Unique lists them:",
          sorted(eq.uniqueValues(eq.fields().indexOf("place")))[:5])

    for text in ('"depth" IS NULL', '"depth" = NULL', '"depth" IS NOT NULL', '"depth" > 300', '"depth" <= 300',
                 'NOT ("depth" > 300)', '"mag" >= 9', '"mag" >= 8', '"nst" IS NULL', '"magError" IS NULL'):
        print(f"filter {text:24} keeps {count(eq, text)}")
    for f in eq.getFeatures(QgsFeatureRequest(QgsExpression('"depth" IS NULL'))):
        print("  no depth:", f["time"].toString("yyyy-MM-dd hh:mm"), f["mag"], f["magType"], f["net"], f["place"])

    prov = QgsVectorLayer(f"{DATA / 'indonesia.gpkg'}|layername=provinces", "provinces", "ogr")
    print(f"provinces: {prov.featureCount()} features; fields " + " | ".join(f"{f.name()} {f.typeName()}" for f in prov.fields()))


main()
app.exitQgis()
