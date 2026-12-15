"""Measure what Chapter 6 says: sizes and colours from expressions, and the legend that goes with them.

  python-qgis.bat qgis/check_ch06.py

Loads sample-data/earthquakes.csv with the layer filter of Chapter 5, evaluates the scale functions at chosen
magnitudes, the colours of ramp_color at chosen depths, the expressions the Size Assistant writes, and the size
legend of a categorized renderer by depth class. The numbers are in the ledger.
"""
from pathlib import Path

from qgis.core import (QgsApplication, QgsCategorizedSymbolRenderer, QgsDataDefinedSizeLegend, QgsExpression,
                       QgsExpressionContext, QgsExpressionContextUtils, QgsFeatureRequest, QgsField, QgsMarkerSymbol,
                       QgsProperty, QgsRendererCategory, QgsSizeScaleTransformer, QgsVectorLayer)
from qgis.PyQt.QtCore import QMetaType

ROOT = Path(__file__).resolve().parents[1]
URI = "?type=csv&detectTypes=yes&xField=longitude&yField=latitude&crs=EPSG:4326&geomType=point"
DEPTH_CLASS = """CASE
  WHEN "depth" IS NULL THEN 'unknown'
  WHEN "depth" <= 70 THEN 'shallow'
  WHEN "depth" <= 300 THEN 'intermediate'
  ELSE 'deep'
END"""
MAGS = (4.5, 5, 6, 6.9, 7, 8, 9.1)
SIZES = {
    "linear": 'scale_linear({m}, 4.5, 9.1, 1, 8)',
    "polynomial 0.5": 'scale_polynomial({m}, 4.5, 9.1, 1, 8, 0.5)',
    "polynomial 2": 'scale_polynomial({m}, 4.5, 9.1, 1, 8, 2)',
    "exponential 2": 'scale_exponential({m}, 4.5, 9.1, 1, 8, 2)',
    "exponential 0.5": 'scale_exponential({m}, 4.5, 9.1, 1, 8, 0.5)',
}
COLOUR = "ramp_color('Viridis', scale_linear({d}, 0, 700, 0, 1))"
COLOUR_300 = "ramp_color('Viridis', scale_linear({d}, 0, 300, 0, 1))"

app = QgsApplication([], False)
app.initQgis()


def value(text, layer=None):
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(layer) if layer else [])
    e = QgsExpression(text)
    v = e.evaluate(context)
    return v if not e.hasEvalError() else f"ERROR {e.evalErrorString()}"


def groups(layer, expression):
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(layer))
    e = QgsExpression(expression)
    e.prepare(context)
    out = {}
    for f in layer.getFeatures():
        context.setFeature(f)
        v = e.evaluate(context)
        out[v] = out.get(v, 0) + 1
    return out


def main():
    eq = QgsVectorLayer((ROOT / "sample-data" / "earthquakes.csv").as_uri() + URI, "earthquakes", "delimitedtext")
    eq.setSubsetString('"longitude" >= 92')
    assert eq.featureCount() == 46804
    eq.addExpressionField(DEPTH_CLASS, QgsField("depth_class", QMetaType.Type.QString))

    print("filtered layer: mag", value('minimum("mag")', eq), "to", value('maximum("mag")', eq),
          "| depth", value('minimum("depth")', eq), "to", value('maximum("depth")', eq),
          "| NULL depth", value('count("id", filter:="depth" IS NULL)', eq))
    print("depth_class:", groups(eq, '"depth_class"'))
    print("depth quantiles: median", value('median("depth")', eq), "| q3", value('q3("depth")', eq),
          "| deeper than 300", value('count("id", filter:="depth" > 300)', eq),
          "| deeper than 600", value('count("id", filter:="depth" > 600)', eq))

    print("sizes in mm at magnitudes", MAGS)
    for name, text in SIZES.items():
        print(f"  {name:16}", [round(value(text.format(m=m)), 2) for m in MAGS])
    print("  the size expression itself, \"mag\":", list(MAGS))
    print("outside the domain: scale_linear(3.38, ...) =", value(SIZES["linear"].format(m=3.38)),
          "| scale_linear(9.5, ...) =", value(SIZES["linear"].format(m=9.5)),
          "| scale_linear(NULL, ...) =", repr(value(SIZES["linear"].format(m="NULL"))))

    print("areas, as diameter squared, relative to M4.5 (diameter 1 mm):")
    for name in ("linear", "polynomial 0.5"):
        d = [value(SIZES[name].format(m=m)) for m in MAGS]
        print(f"  {name:16}", [round(x * x, 1) for x in d])
    print("energy ratio M9.1 against M4.5, 10^(1.5 x 4.6):", value("10 ^ (1.5 * (9.1 - 4.5))"),
          "| M6.9 against M4.5:", value("10 ^ (1.5 * (6.9 - 4.5))"))

    print("Size Assistant expressions (domain 4.5 to 9.1, sizes 1 to 8 mm, NULL size 0):")
    for t in ("Linear", "Area", "Flannery", "Exponential"):
        tr = QgsSizeScaleTransformer(getattr(QgsSizeScaleTransformer, t), 4.5, 9.1, 1, 8, 0, 1)
        print(f"  {t:12} exponent {tr.exponent()}: {tr.toExpression(chr(34) + 'mag' + chr(34))}")

    print("colours from ramp_color at depths (0 to 700 km | 0 to 300 km):")
    for d in (0, 10, 35, 70, 150, 300, 500, 700, "NULL"):
        print(f"  {d}: {value(COLOUR.format(d=d))} | {value(COLOUR_300.format(d=d))}")
    print("  ramp_color('Viridis', NULL):", repr(value("ramp_color('Viridis', NULL)")))

    # the style of the chapter: categories by depth class, size from the Size Assistant (Area), collapsed legend
    symbol = QgsMarkerSymbol.createSimple({"name": "circle", "size": "2"})
    tr = QgsSizeScaleTransformer(QgsSizeScaleTransformer.Exponential, 4.5, 9.1, 1, 8, 0, 2)
    prop = QgsProperty.fromField("mag")
    prop.setTransformer(tr)
    symbol.setDataDefinedSize(prop)
    print("data-defined size as the layer stores it:", symbol.dataDefinedSize().asExpression())
    categories = [QgsRendererCategory(v, symbol.clone(), v) for v in ("shallow", "intermediate", "deep", "unknown")]
    renderer = QgsCategorizedSymbolRenderer("depth_class", categories)
    renderer.setSourceSymbol(symbol.clone())
    def size_legend(kind, classes=None):          # the renderer takes the legend over: a new one each time
        legend = QgsDataDefinedSizeLegend()
        legend.setLegendType(kind)
        legend.setTitle("Magnitude")
        if classes:
            legend.setClasses([QgsDataDefinedSizeLegend.SizeClass(m, f"M{m}") for m in classes])
        return legend
    for kind, name in ((QgsDataDefinedSizeLegend.LegendCollapsed, "collapsed"), (QgsDataDefinedSizeLegend.LegendSeparated, "separated")):
        for classes in (None, (5, 6, 7, 8, 9)):
            renderer.setDataDefinedSizeLegend(size_legend(kind, classes))
            print(f"legend items, {name}, classes {classes or 'automatic'}:")
            for item in renderer.legendSymbolItems():
                print(f"  '{item.label()}'", round(item.symbol().size(), 3) if item.symbol() else "")
    plain = QgsMarkerSymbol.createSimple({"name": "circle", "size": "2"})
    plain.setDataDefinedSize(QgsProperty.fromExpression(SIZES["polynomial 0.5"].format(m='"mag"')))
    renderer2 = QgsCategorizedSymbolRenderer("depth_class", [QgsRendererCategory("shallow", plain.clone(), "shallow")])
    renderer2.setSourceSymbol(plain.clone())
    renderer2.setDataDefinedSizeLegend(QgsDataDefinedSizeLegend())
    print("legend items with a typed expression and no transformer:",
          [i.label() for i in renderer2.legendSymbolItems()])

    for m in MAGS:
        print(f"  final style, M{m}: {round(tr.size(m), 3)} mm")
    print("final style counts: M below 6", value('count("id", filter:="mag" < 6)', eq), "| M7 or more", value('count("id", filter:="mag" >= 7)', eq))
    print("rendering order: the first five drawn with ORDER BY \"mag\" DESC:",
          [f["mag"] for f in eq.getFeatures(QgsFeatureRequest().addOrderBy('"mag"', False).setLimit(5))])


main()
app.exitQgis()
