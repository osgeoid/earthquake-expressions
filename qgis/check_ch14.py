"""Measure what Chapter 14 says: expressions as parameters of Processing algorithms (Field calculator, Geometry by
expression, Extract by expression) and on the printed page (labels with [% %], an atlas of the four main shocks of
Lombok 2018, a line colour that follows the atlas).

  python-qgis.bat qgis/check_ch14.py

Rebuilds the project state of Chapter 11 and 12 that the chapter starts from (lombok_2018 with the virtual field
main, the layer main shocks with the relation main_shock and the virtual field aftershocks, the project variable
strong = 7), runs the algorithms, builds the layout and exports its four pages into a temporary folder (printed).
"""
import collections
import sys
import tempfile
import time
from pathlib import Path

from qgis.core import (QgsApplication, QgsExpression, QgsExpressionContext, QgsExpressionContextUtils, QgsFeatureRequest,
                       QgsField, QgsLayoutExporter, QgsLayoutItemLabel, QgsLayoutItemMap, QgsLayoutPoint, QgsLayoutSize,
                       QgsLineSymbol, QgsPrintLayout, QgsProject, QgsProperty, QgsRectangle, QgsRelation,
                       QgsSingleSymbolRenderer, QgsSymbolLayer, QgsUnitTypes, QgsVectorLayer)
from qgis.PyQt.QtCore import QMetaType

ROOT = Path(__file__).resolve().parents[1]
URI = "?type=csv&detectTypes=yes&xField=longitude&yField=latitude&crs=EPSG:4326&geomType=point"
MAIN = ("array_last(aggregate('lombok_2018', 'array_agg', \"id\",\n"
        "  filter:=\"mag\" >= 6 AND \"time\" <= attribute(@parent, 'time'), order_by:=\"time\"))")
KM = ("with_variable('utm', 'EPSG:' || (if($y < 0, 32700, 32600) + floor(($x + 180) / 6) + 1),\n"
      "  round(distance(transform($geometry, 'EPSG:4326', @utm),\n"
      "                 transform(geometry(get_feature('main shocks', 'id', \"main\")), 'EPSG:4326', @utm)) / 1000, 1))")
LINE = "make_line(geometry(get_feature('main shocks', 'id', \"main\")), $geometry)"
TITLE = "[% \"title\" %]"
DETAIL = ("[% format_date(convert_timezone(datetime_from_epoch(\"time\"), timezone_from_id('Asia/Makassar')), 'd MMMM yyyy HH:mm t', 'id') %]"
          " - [% \"aftershocks\" %] events, the farthest [% aggregate('aftershocks', 'max', \"km\", "
          "filter:=\"main\" = attribute(@atlas_feature, 'id')) %] km away")
FOOT = "Page [% @atlas_featurenumber %] of [% @atlas_totalfeatures %] - made [% format_date(now(), 'd MMMM yyyy') %]"
COLOUR = "if(\"main\" = attribute(@atlas_feature, 'id'), '#d7301f', '#c8c8c8')"

app = QgsApplication([], False)
app.initQgis()
sys.path.append(str(Path(QgsApplication.pkgDataPath()) / "python" / "plugins"))
import processing  # noqa: E402
from processing.core.Processing import Processing  # noqa: E402
Processing.initialize()


def describe(alg_id):
    alg = QgsApplication.processingRegistry().algorithmById(alg_id)
    print(f"   {alg_id}: '{alg.displayName()}' in group '{alg.group()}'; parameters: " +
          " | ".join(f"{p.name()}: '{p.description()}'" for p in alg.parameterDefinitions()))
    return alg


def main():
    out = Path(tempfile.mkdtemp(prefix="ch14-"))
    print("--- output folder:", out)
    prj = QgsProject.instance()
    eq = QgsVectorLayer((ROOT / "sample-data" / "earthquakes.csv").as_uri() + URI, "earthquakes", "delimitedtext")
    eq.setSubsetString('"longitude" >= 92')
    lb = QgsVectorLayer(str(ROOT / "sample-data" / "lombok_2018.geojson"), "lombok_2018", "ogr")
    ms = QgsVectorLayer(str(ROOT / "sample-data" / "lombok_2018.geojson"), "main shocks", "ogr")
    ms.setSubsetString('"mag" >= 6')
    for layer in (eq, lb, ms):
        assert layer.isValid()
        prj.addMapLayer(layer)
    lb.addExpressionField(MAIN, QgsField("main", QMetaType.Type.QString))
    rel = QgsRelation()
    rel.setReferencingLayer(lb.id())
    rel.setReferencedLayer(ms.id())
    rel.addFieldPair("main", "id")
    rel.setId("main_shock")
    rel.setName("aftershocks")
    prj.relationManager().addRelation(rel)
    ms.addExpressionField("relation_aggregate('main_shock', 'count', \"id\")", QgsField("aftershocks", QMetaType.Type.Int))
    QgsExpressionContextUtils.setProjectVariable(prj, "strong", "7")
    print("   state: lombok_2018", lb.featureCount(), "| main shocks", ms.featureCount(), "| relation valid", rel.isValid(),
          "| aftershocks", [f["aftershocks"] for f in sorted(ms.getFeatures(), key=lambda f: f["time"])])

    print("--- 0. algorithms")
    fc = describe("native:fieldcalculator")
    describe("native:geometrybyexpression")
    describe("native:extractbyexpression")
    print("   FIELD_TYPE options:", fc.parameterDefinition("FIELD_TYPE").options())
    gt = QgsApplication.processingRegistry().algorithmById("native:geometrybyexpression").parameterDefinition("OUTPUT_GEOMETRY")
    print("   OUTPUT_GEOMETRY options:", gt.options(), "default", gt.defaultValue())

    print("--- 1. Field calculator (Processing): km to the main shock\n" + KM)
    t = time.time()
    res = processing.run("native:fieldcalculator", {"INPUT": lb, "FIELD_NAME": "km", "FIELD_TYPE": 0, "FIELD_LENGTH": 0,
                                                     "FIELD_PRECISION": 0, "FORMULA": KM, "OUTPUT": "memory:"})
    calc = res["OUTPUT"]
    print(f"   {time.time() - t:.1f} s; output fields {calc.fields().names()}; features {calc.featureCount()}")
    print("   input still has km?", "km" in lb.fields().names(), "| main in output is",
          "virtual" if calc.fields().fieldOrigin(calc.fields().indexOf("main")) == 3 else "stored",
          f"(origin {calc.fields().fieldOrigin(calc.fields().indexOf('main'))})")
    kms = {f["id"]: f["km"] for f in calc.getFeatures()}
    nulls = [k for k, v in kms.items() if v is None or v != v]
    print(f"   km NULL: {len(nulls)} {nulls}; zero: {sum(1 for v in kms.values() if v == 0)}")
    per = collections.defaultdict(list)
    for f in calc.getFeatures():
        if f["main"]:
            per[f["main"]].append(f["km"])
    for k, v in sorted(per.items()):
        v = sorted(v)
        print(f"   {k}: n {len(v)}, max {v[-1]}, median {v[len(v) // 2]}")
    far = max((f for f in calc.getFeatures() if f["km"]), key=lambda f: f["km"])
    print(f"   farthest: {far['id']} {far['title']} mag {far['mag']} km {far['km']} main {far['main']}")
    t = time.time()
    n = sum(1 for _ in calc.getFeatures(QgsFeatureRequest().setFilterExpression("\"main\" = 'us1000g3ub'")))
    t1 = time.time() - t
    t = time.time()
    n2 = sum(1 for _ in lb.getFeatures(QgsFeatureRequest().setFilterExpression("\"main\" = 'us1000g3ub'")))
    print(f"   filter main = us1000g3ub: output {n} in {t1:.3f} s; virtual field on lombok_2018 {n2} in {time.time() - t:.3f} s")

    print("--- 2. Geometry by expression:", LINE)
    t = time.time()
    res = processing.run("native:geometrybyexpression", {"INPUT": calc, "OUTPUT_GEOMETRY": 1, "WITH_Z": False, "WITH_M": False,
                                                          "EXPRESSION": LINE, "OUTPUT": str(out / "aftershocks.gpkg")})
    print(f"   {time.time() - t:.1f} s")
    lines = QgsVectorLayer(res["OUTPUT"], "aftershocks", "ogr")
    lines.setName("aftershocks")
    prj.addMapLayer(lines)
    feats = list(lines.getFeatures())
    empty = [g["id"] for g in feats if g.geometry().isNull() or g.geometry().isEmpty()]
    print(f"   features {len(feats)}; wkb {lines.wkbType()}; fields {lines.fields().names()}; null or empty geometry {empty}")
    zero = [g["id"] for g in feats if not g.geometry().isEmpty() and g.geometry().length() == 0]
    print(f"   lines of length 0: {zero}")
    e = QgsExpression("round(length(transform($geometry, 'EPSG:4326', 'EPSG:32750')) / 1000, 1) = \"km\"")
    c = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(lines))
    agree = collections.Counter()
    for g in feats:
        c.setFeature(g)
        agree[e.evaluate(c)] += 1
    print("   UTM 50S line length = km:", dict(agree))

    print("--- 3. Extract by expression")
    for layer, text in ((eq, '"mag" >= @strong'), (eq, '"mag" >= @strong AND "depth" > 300'), (lines, '"km" > 30')):
        res = processing.run("native:extractbyexpression", {"INPUT": layer, "EXPRESSION": text, "OUTPUT": "memory:"})
        print(f"   {layer.name()}: {text}: {res['OUTPUT'].featureCount()}")
    res = processing.run("native:extractbyexpression", {"INPUT": eq, "EXPRESSION": '"mag" >= @strongest', "OUTPUT": "memory:"})
    print("   with an unknown variable @strongest:", res["OUTPUT"].featureCount())

    print("--- 4. print layout and atlas")
    line = QgsLineSymbol.createSimple({"line_color": "#c8c8c8", "line_width": "0.3"})
    line.symbolLayer(0).setDataDefinedProperty(QgsSymbolLayer.Property.StrokeColor, QgsProperty.fromExpression(COLOUR))
    lines.setRenderer(QgsSingleSymbolRenderer(line))
    layout = QgsPrintLayout(prj)
    layout.initializeDefaults()
    layout.setName("Main shocks")
    prj.layoutManager().addLayout(layout)
    page = layout.pageCollection().page(0)
    print("   page size mm:", page.pageSize().width(), page.pageSize().height())
    mp = QgsLayoutItemMap(layout)
    mp.attemptMove(QgsLayoutPoint(10, 30, QgsUnitTypes.LayoutMillimeters))
    mp.attemptResize(QgsLayoutSize(277, 160, QgsUnitTypes.LayoutMillimeters))
    mp.setLayers([lines, lb])
    mp.setExtent(QgsRectangle(115.6, -8.9, 117.1, -7.9))
    layout.addLayoutItem(mp)
    labels = {}
    for name, text, y in (("title", TITLE, 8), ("detail", DETAIL, 18), ("foot", FOOT, 195)):
        lab = QgsLayoutItemLabel(layout)
        lab.setText(text)
        lab.attemptMove(QgsLayoutPoint(10, y, QgsUnitTypes.LayoutMillimeters))
        lab.attemptResize(QgsLayoutSize(277, 10, QgsUnitTypes.LayoutMillimeters))
        layout.addLayoutItem(lab)
        labels[name] = lab
    atlas = layout.atlas()
    atlas.setCoverageLayer(ms)
    atlas.setEnabled(True)
    atlas.setSortFeatures(True)
    atlas.setSortExpression('"time"')
    atlas.setFilenameExpression("'main_shock_' || @atlas_featurenumber")
    mp.setAtlasDriven(True)
    mp.setAtlasScalingMode(QgsLayoutItemMap.Auto)
    mp.setAtlasMargin(0.10)
    print("   atlas count:", atlas.updateFeatures())
    atlas.beginRender()
    for i in range(atlas.count()):
        atlas.seekTo(i)
        atlas.refreshCurrentFeature()
        print(f"   page {i + 1}: " + " || ".join(f"{k}: {labels[k].currentText()!r}" for k in ("title", "detail", "foot")))
        print(f"      file {atlas.currentFilename()}; map extent {mp.extent().toString(3)}, scale 1:{mp.scale():,.0f}")
        if i == 1:
            wrong = QgsLayoutItemLabel(layout)
            wrong.setText(DETAIL.replace("attribute(@atlas_feature, 'id')", '"id"'))
            layout.addLayoutItem(wrong)
            plain = QgsLayoutItemLabel(layout)
            plain.setText('"title"')
            layout.addLayoutItem(plain)
            var = QgsLayoutItemLabel(layout)
            var.setText("[% @strongest %]|[% @strong %]")
            layout.addLayoutItem(var)
            print(f"      with filter \"main\" = \"id\": {wrong.currentText()!r}; text '\"title\"' without brackets: "
                  f"{plain.currentText()!r}; [% @strongest %]|[% @strong %]: {var.currentText()!r}")
    atlas.endRender()
    print("   after the atlas, detail label:", repr(labels["detail"].currentText()))
    settings = QgsLayoutExporter.ImageExportSettings()
    settings.dpi = 60
    result, error = QgsLayoutExporter.exportToImage(atlas, str(out / "page.png"), "png", settings)
    print("   export:", result, error, sorted(p.name for p in out.glob("*.png")))


main()
app.exitQgis()
