"""Measure what Chapter 7 says: which earthquakes get a label, and what the label expressions write.

  python-qgis.bat qgis/check_ch07.py

Loads sample-data/earthquakes.csv with the layer filter of Chapter 5, counts the earthquakes each label condition
keeps, and evaluates the label expressions of the chapter on chosen earthquakes. The numbers are in the ledger.
"""
from pathlib import Path

from qgis.core import (QgsApplication, QgsExpression, QgsExpressionContext, QgsExpressionContextUtils,
                       QgsFeatureRequest, QgsVectorLayer)

ROOT = Path(__file__).resolve().parents[1]
URI = "?type=csv&detectTypes=yes&xField=longitude&yField=latitude&crs=EPSG:4326&geomType=point"
LINE1 = "'M' || \"mag\" || '  ' || format_date(\"time\", 'd MMM yyyy')"
LABELS = {
    "plain": '"place"',
    "two lines": LINE1 + " || '\\n' || \"place\"",
    "case": "CASE WHEN \"mag\" >= 7 THEN " + LINE1 + " || '\\n' || \"place\" END",
    "wrapped": LINE1 + " || '\\n' || wordwrap(\"place\", 22)",
    "html": "'<b>M' || \"mag\" || '</b>  ' || format_date(\"time\", 'd MMM yyyy') || '<br>' || wordwrap(\"place\", 22, ' ')",
    "html wrapped": "'<b>M' || \"mag\" || '</b>  ' || format_date(\"time\", 'd MMM yyyy') || '<br>' || replace(wordwrap(\"place\", 22), '\\n', '<br>')",
    "font size": 'scale_linear("mag", 7, 9.1, 8, 14)',
    "priority": 'scale_linear("mag", 7, 9.1, 5, 10)',
}
IDS = {"2004 Sumatra": "official20041226005853450_30", "Lombok M6.9": "us1000g3ub"}

app = QgsApplication([], False)
app.initQgis()


def count(layer, expression):
    return sum(1 for _ in layer.getFeatures(QgsFeatureRequest(QgsExpression(expression))))


def on(layer, feature, text):
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(layer))
    context.setFeature(feature)
    e = QgsExpression(text)
    v = e.evaluate(context)
    return f"ERROR {e.evalErrorString()}" if e.hasEvalError() else v


def main():
    eq = QgsVectorLayer((ROOT / "sample-data" / "earthquakes.csv").as_uri() + URI, "earthquakes", "delimitedtext")
    eq.setSubsetString('"longitude" >= 92')
    assert eq.featureCount() == 46804
    for text in ('"mag" >= 7', '"mag" = 6.9', '"mag" >= 6.9', '"mag" >= 8', '"mag" >= 7 AND "mag" < 8',
                 '"mag" >= 6', '"mag" >= 7 AND "depth" > 300', '"mag" >= 7 AND year("time") >= 2000'):
        print(f"{text:40} keeps {count(eq, text)}")
    for m in (7, 7.05, 7.15, 7.73, 9.1):
        print(f"format_number({m}, 1) =", repr(QgsExpression(f"format_number({m}, 1)").evaluate()),
              f"| 'M' || {m} =", repr(QgsExpression(f"'M' || {m}").evaluate()),
              f"| concat('M', {m}) =", repr(QgsExpression(f"concat('M', {m})").evaluate()))
    print("length('a\\nb') =", QgsExpression("length('a\\nb')").evaluate())

    from qgis.core import QgsPalLayerSettings
    definition = QgsPalLayerSettings.propertyDefinitions()[QgsPalLayerSettings.Property.Priority]
    print("priority property:", definition.name(), "|", definition.description(), "|", definition.helpText(),
          "| default priority of new settings:", QgsPalLayerSettings().priority)
    print("length('a\\\\nb') =", QgsExpression("length('a\\\\nb')").evaluate(), repr(QgsExpression("'a\\\\nb'").evaluate()))
    strong = list(eq.getFeatures(QgsFeatureRequest(QgsExpression('"mag" >= 7'))))
    lengths = sorted(len(f["place"]) for f in strong)
    print(f"place of the M7+: shortest {lengths[0]}, longest {lengths[-1]} characters, median {lengths[len(lengths) // 2]};"
          f" over 22 characters {sum(1 for n in lengths if n > 22)}")
    longest = max(strong, key=lambda f: len(f["place"]))
    print("longest place:", repr(longest["place"]), "| id", longest["id"], "| wrapped:",
          repr(on(eq, longest, 'wordwrap("place", 22)')))
    print("places of the M8+:", sorted({f["place"] for f in strong if f["mag"] >= 8}))

    for name, fid in IDS.items():
        f = next(eq.getFeatures(QgsFeatureRequest(QgsExpression(f"\"id\" = '{fid}'"))), None)
        if f is None:
            fid_largest = next(eq.getFeatures(QgsFeatureRequest().addOrderBy('"mag"', False).setLimit(1)))
            print(f"{name}: id {fid} not found; the largest is {fid_largest['id']}")
            f = fid_largest
        print(f"== {name} ({f['id']}, M{f['mag']}, place {f['place']!r})")
        for label, text in LABELS.items():
            print(f"  {label:13} {on(eq, f, text)!r}")


main()
app.exitQgis()
