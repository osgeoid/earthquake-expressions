"""Measure what Chapter 2 says: operators, conditions, and the classes of depth and magnitude.

  python-qgis.bat qgis/check_ch02.py

Loads sample-data/earthquakes.csv as Chapter 1 does, adds the two virtual fields of the chapter, and prints what each
expression of the chapter returns: on the largest earthquake, and as a filter over all 46,805. Ends with the check
of the chapter: earthquakes of M7 or more in the box from 2000 to 2021, against the worldwide counts that USGS
publishes for those years. The numbers are in the ledger.
"""
from pathlib import Path

from qgis.core import (QgsApplication, QgsExpression, QgsExpressionContext, QgsExpressionContextUtils, QgsField,
                       QgsFeatureRequest, QgsVectorLayer)
from qgis.PyQt.QtCore import QMetaType

ROOT = Path(__file__).resolve().parents[1]
URI = "?type=csv&detectTypes=yes&xField=longitude&yField=latitude&crs=EPSG:4326&geomType=point"
DEPTH_CLASS = """CASE
  WHEN "depth" IS NULL THEN 'unknown'
  WHEN "depth" <= 70 THEN 'shallow'
  WHEN "depth" <= 300 THEN 'intermediate'
  ELSE 'deep'
END"""
DEPTH_CLASS_NO_NULL = """CASE
  WHEN "depth" <= 70 THEN 'shallow'
  WHEN "depth" <= 300 THEN 'intermediate'
  ELSE 'deep'
END"""
DEPTH_CLASS_WRONG_ORDER = """CASE
  WHEN "depth" IS NULL THEN 'unknown'
  WHEN "depth" <= 300 THEN 'intermediate'
  WHEN "depth" <= 70 THEN 'shallow'
  ELSE 'deep'
END"""
MAG_CLASS = """CASE
  WHEN "mag" >= 8 THEN '8 or more'
  WHEN "mag" >= 7 THEN '7 to 7.9'
  WHEN "mag" >= 6 THEN '6 to 6.9'
  WHEN "mag" >= 5 THEN '5 to 5.9'
  ELSE 'below 5'
END"""
# USGS, "Worldwide Earthquakes 2000-2021", https://www.usgs.gov/programs/earthquake-hazards/lists-maps-and-statistics
# (read 2026-12-15): per year, the number of 8.0+ and of 7 to 7.9.
WORLD = {2000: (1, 14), 2001: (1, 15), 2002: (0, 13), 2003: (1, 14), 2004: (2, 14), 2005: (1, 10), 2006: (2, 9),
         2007: (4, 14), 2008: (0, 12), 2009: (1, 16), 2010: (1, 23), 2011: (1, 19), 2012: (2, 12), 2013: (2, 17),
         2014: (1, 11), 2015: (1, 18), 2016: (0, 16), 2017: (1, 6), 2018: (1, 16), 2019: (1, 9), 2020: (0, 9),
         2021: (3, 16)}

app = QgsApplication([], False)
app.initQgis()


def count(layer, expression):
    request = QgsFeatureRequest(QgsExpression(expression))
    return sum(1 for _ in layer.getFeatures(request))


def groups(layer, expression):
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(layer))
    e = QgsExpression(expression)
    e.prepare(context)
    out = {}
    for f in layer.getFeatures():
        context.setFeature(f)
        v = e.evaluate(context)
        out[v] = out.get(v, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


def main():
    eq = QgsVectorLayer((ROOT / "sample-data" / "earthquakes.csv").as_uri() + URI, "earthquakes", "delimitedtext")
    assert eq.isValid() and eq.featureCount() == 46805
    eq.addExpressionField(DEPTH_CLASS, QgsField("depth_class", QMetaType.Type.QString))
    eq.addExpressionField(MAG_CLASS, QgsField("mag_class", QMetaType.Type.QString))

    big = next(eq.getFeatures(QgsFeatureRequest(QgsExpression('"mag" >= 9'))))
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(eq))
    context.setFeature(big)
    print(f"largest: {big['time'].toString('yyyy-MM-dd hh:mm')} UTC, mag {big['mag']} {big['magType']}, depth {big['depth']}, {big['place']}")
    for text in ('"mag" + 1', '"mag" - 4.5', '"mag" * 2', '"mag" / 2', '"mag" ^ 2', '"depth" / 10', '"depth" // 10',
                 '"depth" % 10', '"mag" - 4.5 * 2', '("mag" - 4.5) * 2', '"mag" >= 8', '"mag" = 9.1', '"mag" <> 9.1',
                 "\"magType\" = 'mw'", "\"magType\" = 'MW'", "\"magType\" ILIKE 'MW'", '"mag" >= 8 AND "depth" > 300',
                 "if(\"mag\" >= 7, 'M7 or more', 'below M7')", "\"depth\" BETWEEN 0 AND 70", "TRUE", "1 = 1", "'a' < 'b'",
                 "'9' < '10'", "9 < 10", '"mag" > \'8\''):
        e = QgsExpression(text)
        print(f"  {text:34} -> {e.evaluate(context)!r}" + (f"   [error: {e.parserErrorString() or e.evalErrorString()}]"
                                                             if e.hasParserError() or e.hasEvalError() else ""))

    print("filters over all 46,805:")
    for text in ('"mag" >= 8', '"mag" >= 7', '"mag" < 5', '"mag" = 7', '"mag" <> 7',
                 "\"magType\" = 'mb'", "\"magType\" = 'mB'", "\"magType\" = 'Mb'", "\"magType\" ILIKE 'mb'",
                 "lower(\"magType\") = 'mb'", "\"magType\" LIKE 'mw%'", "\"magType\" LIKE 'mw_'", "\"magType\" LIKE 'MW%'",
                 "\"magType\" ILIKE 'mw%'", "\"magType\" IN ('mw', 'mww', 'mwc', 'mwb', 'mwr')",
                 "\"magType\" NOT IN ('mw', 'mww', 'mwc', 'mwb', 'mwr')",
                 '"mag" >= 7 AND "depth" > 300', '"mag" >= 7 OR "depth" > 300', 'NOT "depth" > 300',
                 "\"magType\" = 'mw' OR \"magType\" = 'mww' AND \"mag\" >= 8",
                 "(\"magType\" = 'mw' OR \"magType\" = 'mww') AND \"mag\" >= 8",
                 "\"magType\" = 'mw' OR (\"magType\" = 'mww' AND \"mag\" >= 8)",
                 '"depth" BETWEEN 0 AND 70', '"depth" BETWEEN 70 AND 300', '"depth" BETWEEN 300 AND 700',
                 '"depth" = 70', '"depth" = 300', '"depth" > 700', '"depth" = 10', '"depth" = 33', '"depth" = 35',
                 "\"place\" LIKE '%Lombok%'", "\"place\" LIKE '%lombok%'", "\"place\" ILIKE '%lombok%'",
                 "\"place\" LIKE '%Indonesia'", "\"place\" LIKE '%Indonesia%'", "\"place\" LIKE '%Sea'",
                 '"mag" BETWEEN 7 AND 7.9', '"mag" >= 7 AND "mag" < 8'):
        print(f"  {text:58} keeps {count(eq, text)}")
    for t in ("mB", "Mb"):
        rows = [(f["time"].toString("yyyy-MM-dd"), f["mag"], f["net"], f["magSource"]) for f in
                eq.getFeatures(QgsFeatureRequest(QgsExpression(f"\"magType\" = '{t}'")))]
        print(f"  magType {t}: {rows}")
    print("magnitudes between 7.9 and 8:", count(eq, '"mag" > 7.9 AND "mag" < 8'),
          "| distinct mag values with two decimals:", count(eq, 'round("mag", 1) <> "mag"'))

    print("depth_class:", groups(eq, DEPTH_CLASS))
    print("depth_class without the NULL line:", groups(eq, DEPTH_CLASS_NO_NULL))
    print("depth_class with the lines in the wrong order:", groups(eq, DEPTH_CLASS_WRONG_ORDER))
    print("mag_class:", groups(eq, MAG_CLASS))
    print("filter on the virtual field \"depth_class\" = 'deep':", count(eq, "\"depth_class\" = 'deep'"))

    print("more filters:")
    for text in ("\"magType\" = 'mw'", "\"magType\" = 'mww'", '"depth" < 0', '"longitude" < 90', '"longitude" < 92',
                 '"longitude" < 92 OR "longitude" > 143 OR "latitude" < -13 OR "latitude" > 8',
                 'NOT ("longitude" BETWEEN 92 AND 143 AND "latitude" BETWEEN -13 AND 8)',
                 '"depth" = 33 AND "depthError" IS NULL', '"depth" = 33 AND "depthError" = 0',
                 '"depth" = 10 AND "depthError" IS NULL', '"depth" = 10 AND "depthError" = 0',
                 '"depth" <> 33 AND "depth" <> 10 AND "depthError" IS NULL',
                 '"depth" = 33 AND year("time") < 1970', '"depth" = 33 AND year("time") >= 1970',
                 'nullif("depth", 33) IS NULL'):
        print(f"  {text:58} keeps {count(eq, text)}")
    far = next(eq.getFeatures(QgsFeatureRequest(QgsExpression('"longitude" < 90'))))
    print(f"  far away: {far['id']} {far['time'].toString('yyyy-MM-dd')} mag {far['mag']} {far['magType']} at {far['longitude']}, {far['latitude']}: {far['place']}")

    # The check: M7 or more in the box against the world, 2000 to 2021
    box8 = count(eq, '"mag" >= 8 AND year("time") BETWEEN 2000 AND 2021')
    box7 = count(eq, '"mag" >= 7 AND "mag" < 8 AND year("time") BETWEEN 2000 AND 2021')
    world8, world7 = sum(v[0] for v in WORLD.values()), sum(v[1] for v in WORLD.values())
    print(f"2000-2021: box M8+ {box8} of world {world8} ({100 * box8 / world8:.1f} %); "
          f"box M7-7.9 {box7} of world {world7} ({100 * box7 / world7:.1f} %); "
          f"M7+ {box8 + box7} of {world8 + world7} ({100 * (box8 + box7) / (world8 + world7):.1f} %)")
    both = '"mag" >= 7 AND year("time") BETWEEN 2000 AND 2021'
    print(f"  {both} keeps {count(eq, both)}")
    per_year = {y: count(eq, f'"mag" >= 8 AND year("time") = {y}') for y in WORLD}
    over = {y: (per_year[y], WORLD[y][0]) for y in WORLD if per_year[y] > WORLD[y][0]}
    print("years with more M8+ in the box than in the world table:", over or "none")


main()
app.exitQgis()
