"""Measure what Chapter 5 says: layer filters, selections and the catalogue by decade.

  python-qgis.bat qgis/check_ch05.py

Loads sample-data/earthquakes.csv as Chapter 1 does, tries the layer filters of the chapter, and counts the
earthquakes by decade, magnitude and source network, with and without the filter. The numbers are in the ledger.
"""
from pathlib import Path

from qgis.core import (QgsApplication, QgsExpression, QgsExpressionContext, QgsExpressionContextUtils,
                       QgsFeatureRequest, QgsVectorLayer)

ROOT = Path(__file__).resolve().parents[1]
URI = "?type=csv&detectTypes=yes&xField=longitude&yField=latitude&crs=EPSG:4326&geomType=point"
DECADE = 'floor(year("time") / 10) * 10'

app = QgsApplication([], False)
app.initQgis()


def count(layer, expression):
    e = QgsExpression(expression)
    assert not e.hasParserError(), (expression, e.parserErrorString())
    return sum(1 for _ in layer.getFeatures(QgsFeatureRequest(e)))


def groups(layer, expression, request=None):
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(layer))
    e = QgsExpression(expression)
    e.prepare(context)
    out = {}
    for f in layer.getFeatures(request or QgsFeatureRequest()):
        context.setFeature(f)
        v = e.evaluate(context)
        out[v] = out.get(v, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: (kv[0] is None, kv[0])))


def evaluate(layer, expression):
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(layer))
    return QgsExpression(expression).evaluate(context)


def main():
    eq = QgsVectorLayer((ROOT / "sample-data" / "earthquakes.csv").as_uri() + URI, "earthquakes", "delimitedtext")
    assert eq.isValid() and eq.featureCount() == 46805

    print("layer filters (setSubsetString):")
    for text in ('"longitude" >= 92', '$x >= 92', 'x(@geometry) >= 92', '"longitude" BETWEEN 92 AND 143',
                 '"longitude" >= 92 AND "mag" >= 6', '"country" = \'Indonesia\''):
        ok = eq.setSubsetString(text)
        print(f"  {text:40} accepted {ok}, featureCount {eq.featureCount()}, error '{eq.dataProvider().error().summary() if not ok else ''}'")
        eq.setSubsetString("")
    eq.setSubsetString('"longitude" >= 92')
    print("with the filter: featureCount", eq.featureCount(), "| min longitude",
          evaluate(eq, 'minimum("longitude")'), "| max", evaluate(eq, 'maximum("longitude")'),
          "| min mag", evaluate(eq, 'minimum("mag")'), "| subsetString", repr(eq.subsetString()))

    print("decade values on two earthquakes:")
    for fid in ("cent19000105190000000", "us1000g3ub"):
        f = next(eq.getFeatures(QgsFeatureRequest(QgsExpression(f"\"id\" = '{fid}'"))))
        context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(eq))
        context.setFeature(f)
        for text in (DECADE, 'year("time") // 10 * 10', 'year("time") / 10', 'left(year("time"), 3) || \'0s\''):
            print(f"  {fid}: {text:34} -> {QgsExpression(text).evaluate(context)!r}")

    print("by decade (filtered layer): count | M below 5 | M5.5+ | M6+ | M7+ | smallest M | networks")
    for decade, n in groups(eq, DECADE).items():
        where = f"{DECADE} = {decade}"
        smallest = min(f["mag"] for f in eq.getFeatures(QgsFeatureRequest(QgsExpression(where))))
        nets = groups(eq, '"net"', QgsFeatureRequest(QgsExpression(where)))
        print(f"  {int(decade)}: {n} | {count(eq, where + ' AND \"mag\" < 5')} | {count(eq, where + ' AND \"mag\" >= 5.5')} | "
              f"{count(eq, where + ' AND \"mag\" >= 6')} | {count(eq, where + ' AND \"mag\" >= 7')} | {smallest} | {nets}")
    print("years 1968 to 1976: count, smallest M, networks")
    for y in range(1968, 1977):
        where = f'year("time") = {y}'
        smallest = min(f["mag"] for f in eq.getFeatures(QgsFeatureRequest(QgsExpression(where))))
        print(f"  {y}: {count(eq, where)}, {smallest}, {groups(eq, chr(34) + 'net' + chr(34), QgsFeatureRequest(QgsExpression(where)))}")
    for text in ['"net" = \'us\'', '"net" = \'us\' AND year("time") < 1973', '"net" ILIKE \'iscgem%\'',
                 '"net" ILIKE \'iscgem%\' AND "mag" < 5.5', '"net" ILIKE \'iscgem%\' AND year("time") >= 1973',
                 '"mag" < 5 AND year("time") < 1973', '"mag" >= 5.5', '"mag" >= 5.5 AND year("time") >= 1973',
                 '"mag" >= 6', '"mag" < 5.5 AND year("time") < 1973', '"mag" >= 5.5 AND year("time") < 1973']:
        print(f"  {text:60} keeps {count(eq, text)}")
    first_us = evaluate(eq, "minimum(\"time\", filter:=\"net\" = 'us')")
    print("first event of net us:", first_us.toString("yyyy-MM-dd HH:mm:ss") if first_us else None)
    eq.selectByExpression('"mag" >= 7')
    sel = eq.selectedFeatureCount()
    from qgis.core import Qgis
    eq.selectByExpression('"depth" > 300', Qgis.SelectBehavior.IntersectSelection)
    inter = eq.selectedFeatureCount()
    eq.selectByExpression('"mag" >= 8', Qgis.SelectBehavior.AddToSelection)
    added = eq.selectedFeatureCount()
    eq.selectByExpression('"mag" >= 8')
    print(f"select mag >= 7: {sel}; filter current selection with depth > 300: {inter}; then add mag >= 8: {added}")
    print("num_selected() with M8+ selected:", evaluate(eq, "num_selected()"),
          "| is_selected() keeps", count(eq, "is_selected()"), "| NOT is_selected() keeps", count(eq, "NOT is_selected()"))
    eq.removeSelection()
    print("M6+ by decade:", groups(eq, DECADE, QgsFeatureRequest(QgsExpression('"mag" >= 6'))))
    print("M5.5+ by decade:", groups(eq, DECADE, QgsFeatureRequest(QgsExpression('"mag" >= 5.5'))))


main()
app.exitQgis()
