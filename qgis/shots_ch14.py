"""Screenshots of Chapter 14: the Processing algorithms Field calculator and Geometry by expression filled in, the
lines from each event of Lombok 2018 to its main shock, and a print layout whose labels and line colours follow an
atlas of the four main shocks.
Run with: python qgis/shoot.py ch14
"""
import json
import os
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, os.environ["SHOT_LIB"])
from qgis.core import (QgsCategorizedSymbolRenderer, QgsDataDefinedSizeLegend, QgsFeatureRequest, QgsField,  # noqa: E402
                       QgsMarkerSymbol, QgsProject, QgsProperty, QgsRendererCategory, QgsSizeScaleTransformer,
                       QgsSymbolLayer, QgsVectorLayer)
from qgis.PyQt.QtCore import QMetaType, QPoint, QTimer  # noqa: E402
from qgis.PyQt.QtGui import QColor  # noqa: E402
from qgis.PyQt.QtWidgets import (QAbstractButton, QApplication, QComboBox, QDialog, QLabel, QListWidget,  # noqa: E402
                                 QVBoxLayout, QWidget)
from qgis.utils import iface  # noqa: E402

import shotlib as s  # noqa: E402

SAMPLE = Path(os.environ["SHOT_LIB"]).parent / "sample-data"
DATA = s.WORK / "gempa" / "data"
URI = "?type=csv&detectTypes=yes&xField=longitude&yField=latitude&crs=EPSG:4326&geomType=point"
DEPTH_CLASS = """CASE
  WHEN "depth" IS NULL THEN 'unknown'
  WHEN "depth" <= 70 THEN 'shallow'
  WHEN "depth" <= 300 THEN 'intermediate'
  ELSE 'deep'
END"""
COLOURS = {"shallow": "#f2b134", "intermediate": "#d1495b", "deep": "#3d2c8d", "unknown": "#9a9a9a"}
from qgis.core import (QgsLabelingResults, QgsPalLayerSettings, QgsPropertyCollection, QgsRectangle,  # noqa: E402
                       QgsTextBufferSettings, QgsTextFormat, QgsVectorLayerSimpleLabeling)
from qgis.PyQt.QtGui import QFont  # noqa: E402

from qgis.core import QgsFillSymbol, QgsGeometryGeneratorSymbolLayer, QgsLineSymbol  # noqa: E402

UTM = "'EPSG:' || (if($y < 0, 32700, 32600) + floor(($x + 180) / 6) + 1)"
RING = ("CASE WHEN \"mag\" >= 7 THEN\n"
        "  with_variable('utm', " + UTM + ",\n"
        "    transform(buffer(transform($geometry, 'EPSG:4326', @utm), 100000), @utm, 'EPSG:4326'))\n"
        "END")
DEGREES = "CASE WHEN \"mag\" >= 7 THEN buffer($geometry, 100000) END"
STICK = ("CASE WHEN \"mag\" >= 6 THEN\n"
         "  with_variable('utm', " + UTM + ",\n"
         "    transform(make_line(transform($geometry, 'EPSG:4326', @utm),\n"
         "                        translate(transform($geometry, 'EPSG:4326', @utm), 0, -\"depth\" * 1000)),\n"
         "              @utm, 'EPSG:4326'))\n"
         "END")
JAVA = QgsRectangle(104.0, -12.5, 120.0, -2.0)
LOMBOK = QgsRectangle(114.3, -10.0, 118.7, -6.8)
notes = []


def find(parent, cls):
    return [w for w in parent.findChildren(QWidget) if w.metaObject().className() == cls]


def wait(n=10):
    for _ in range(n):
        QApplication.processEvents()
        time.sleep(0.1)


def setup():
    iface.messageBar().clearWidgets()
    DATA.mkdir(parents=True)
    for name in ("earthquakes.csv", "indonesia.gpkg", "lombok_2018.geojson"):
        shutil.copy(SAMPLE / name, DATA)
    iface.newProject()
    s.prov = QgsVectorLayer(f"{DATA / 'indonesia.gpkg'}|layername=provinces", "provinces", "ogr")
    QgsProject.instance().addMapLayer(s.prov)
    sym = s.prov.renderer().symbol()
    sym.setColor(QColor("#e8e4da"))
    sym.symbolLayer(0).setStrokeColor(QColor("#9a9384"))
    s.eq = QgsVectorLayer((DATA / "earthquakes.csv").as_uri() + URI, "earthquakes", "delimitedtext")
    s.eq.setSubsetString('"longitude" >= 92')                    # as Chapter 5 leaves it
    QgsProject.instance().addMapLayer(s.eq)
    iface.setActiveLayer(s.eq)
    s.eq.setDisplayExpression('"place"')
    s.eq.addExpressionField(DEPTH_CLASS, QgsField("depth_class", QMetaType.Type.QString))
    categories = []
    for value, colour in COLOURS.items():
        symbol = QgsMarkerSymbol.createSimple({"name": "circle", "color": colour, "size": "1", "outline_style": "no"})
        categories.append(QgsRendererCategory(value, symbol, value))
    renderer = QgsCategorizedSymbolRenderer("depth_class", categories)
    renderer.setSourceSymbol(QgsMarkerSymbol.createSimple({"name": "circle", "color": "#808080", "size": "1", "outline_style": "no"}))
    s.eq.setRenderer(renderer)
    root = QgsProject.instance().layerTreeRoot()
    node = root.findLayer(s.eq.id())
    node.setCustomProperty("showFeatureCount", True)
    node.setExpanded(True)
    root.findLayer(s.prov.id()).setExpanded(False)
    iface.layerTreeView().refreshLayerSymbology(s.prov.id())
    iface.mapCanvas().setExtent(s.eq.extent())
    wait(20)


def legend_rows():
    model = iface.layerTreeView().layerTreeModel()
    index = model.node2index(QgsProject.instance().layerTreeRoot().findLayer(s.eq.id()))
    return " | ".join(str(model.index(r, 0, index).data()) for r in range(model.rowCount(index)))


def refresh_legend():
    s.eq.setRenderer(s.eq.renderer().clone())
    s.eq.countSymbolFeatures()
    for _ in range(60):
        wait(5)
        if "N/A" not in legend_rows():
            break
    iface.layerTreeView().refreshLayerSymbology(s.eq.id())
    s.eq.triggerRepaint()
    wait(20)


def apply_style():
    """What the chapter ends with: Area sizes from the assistant, a collapsed size legend, big ones drawn first."""
    renderer = s.eq.renderer().clone()
    prop = QgsProperty.fromField("mag")
    prop.setTransformer(QgsSizeScaleTransformer(QgsSizeScaleTransformer.Exponential, 4.5, 9.1, 1, 8, 0, 2))
    notes.append("style size expression: " + prop.asExpression())
    source = renderer.sourceSymbol().clone()
    source.setColor(QColor("#808080"))
    source.setDataDefinedSize(prop)
    renderer.setSourceSymbol(source)
    for i, c in enumerate(renderer.categories()):
        sym = c.symbol().clone()
        sym.setDataDefinedSize(prop)
        sym.setOpacity(0.7)
        renderer.updateCategorySymbol(i, sym)
    legend = QgsDataDefinedSizeLegend()
    legend.setLegendType(QgsDataDefinedSizeLegend.LegendCollapsed)
    legend.setTitle("Magnitude")
    hollow = QgsMarkerSymbol.createSimple({"name": "circle", "color": "255,255,255,0", "outline_color": "#555555", "outline_width": "0.2"})
    legend.setSymbol(hollow)
    legend.setClasses([QgsDataDefinedSizeLegend.SizeClass(m, str(m)) for m in (5, 6, 7, 8, 9)])
    renderer.setDataDefinedSizeLegend(legend)
    renderer.setOrderByEnabled(True)
    renderer.setOrderBy(QgsFeatureRequest.OrderBy([QgsFeatureRequest.OrderByClause('"mag"', False)]))
    s.eq.setRenderer(renderer)
    refresh_legend()
    notes.append("legend after style: " + legend_rows())




RING_PLAIN = ("with_variable('utm', " + UTM + ",\n"
              "  transform(buffer(transform($geometry, 'EPSG:4326', @utm), 100000), @utm, 'EPSG:4326'))")
STICK_PLAIN = ("with_variable('utm', " + UTM + ",\n"
               "  transform(make_line(transform($geometry, 'EPSG:4326', @utm),\n"
               "                      translate(transform($geometry, 'EPSG:4326', @utm), 0, -\"depth\" * 1000)),\n"
               "            @utm, 'EPSG:4326'))")
ACEH = QgsRectangle(92.5, 1.0, 99.5, 5.8)


def generator(expression, kind):
    if kind == "fill":
        sub = QgsFillSymbol.createSimple({"color": "255,255,255,0", "outline_color": "#333333", "outline_width": "0.3"})
        layer = QgsGeometryGeneratorSymbolLayer.create({"geometryModifier": expression, "SymbolType": "Fill"})
    else:
        sub = QgsLineSymbol.createSimple({"line_color": "#333333", "line_width": "0.2"})
        layer = QgsGeometryGeneratorSymbolLayer.create({"geometryModifier": expression, "SymbolType": "Line"})
    layer.setSubSymbol(sub)
    return layer


def copy_layer(name, subset, expression, kind):
    """What Duplicate Layer, a layer filter and a symbol made of one geometry generator give."""
    from qgis.core import QgsSingleSymbolRenderer
    layer = s.eq.clone()
    layer.setName(name)
    layer.setSubsetString(subset)
    symbol = QgsMarkerSymbol.createSimple({"name": "circle"})
    symbol.changeSymbolLayer(0, generator(expression, kind))    # the list constructor crashes the symbol dialog
    layer.setRenderer(QgsSingleSymbolRenderer(symbol))
    layer.setLabelsEnabled(False)
    QgsProject.instance().addMapLayer(layer, False)
    QgsProject.instance().layerTreeRoot().insertLayer(0, layer)
    node = QgsProject.instance().layerTreeRoot().findLayer(layer.id())
    node.setCustomProperty("showFeatureCount", True)
    return layer


def settle(extent=None):
    c = iface.mapCanvas()
    if extent:
        c.setExtent(extent)
    wait(10)
    c.refresh()
    c.waitWhileRendering()
    wait(20)


def setup_style():
    apply_style()
    QgsProject.instance().layerTreeRoot().findLayer(s.eq.id()).setExpanded(False)
    settle(s.eq.extent())




from qgis.PyQt import sip  # noqa: E402
from qgis.core import (QgsExpressionContextUtils, QgsLayoutItemLabel, QgsLayoutItemMap, QgsLayoutPoint,  # noqa: E402
                       QgsLayoutSize, QgsPrintLayout, QgsUnitTypes, QgsLineSymbol, QgsSingleSymbolRenderer, QgsRelation,
                       QgsField, QgsLayoutExporter)
from qgis.PyQt.QtCore import QMetaType  # noqa: E402
from qgis.PyQt.QtWidgets import QDockWidget  # noqa: E402
from qgis.PyQt.QtGui import QFont, QAction  # noqa: E402
import processing  # noqa: E402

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
BOX = QgsRectangle(115.55, -8.95, 117.15, -7.95)


def labels_of(w, limit=160):
    return [x.text() for x in w.findChildren(QLabel) if x.isVisible() and x.text() and len(x.text()) < limit]


def more_layers():
    root = QgsProject.instance().layerTreeRoot()
    s.lb = QgsVectorLayer(str(DATA / "lombok_2018.geojson"), "lombok_2018", "ogr")
    s.ms = QgsVectorLayer(str(DATA / "lombok_2018.geojson"), "main shocks", "ogr")
    s.ms.setSubsetString('"mag" >= 6')
    for layer in (s.ms, s.lb):
        QgsProject.instance().addMapLayer(layer)
        layer.setDisplayExpression('"title"')
    s.lb.addExpressionField(MAIN, QgsField("main", QMetaType.Type.QString))
    rel = QgsRelation()
    rel.setReferencingLayer(s.lb.id())
    rel.setReferencedLayer(s.ms.id())
    rel.addFieldPair("main", "id")
    rel.setId("main_shock")
    rel.setName("aftershocks")
    QgsProject.instance().relationManager().addRelation(rel)
    s.ms.addExpressionField("relation_aggregate('main_shock', 'count', \"id\")", QgsField("aftershocks", QMetaType.Type.Int))
    QgsExpressionContextUtils.setProjectVariable(QgsProject.instance(), "strong", "7")
    s.lb.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple(
        {"name": "circle", "color": "#333333", "size": "1.6", "outline_color": "#ffffff", "outline_width": "0.2"})))
    s.ms.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple(
        {"name": "star", "color": "#d7301f", "size": "5", "outline_color": "#ffffff", "outline_width": "0.3"})))
    for layer in (s.eq,):
        root.findLayer(layer.id()).setItemVisibilityChecked(False)
    iface.setActiveLayer(s.lb)
    settle(BOX)


def alg_dialog(name, alg_id, params, layer_param="INPUT"):
    def step():
        dialog = processing.createAlgorithmDialog(alg_id, params)
        dialog.resize(980, 700)
        dialog.show()
        for _ in range(20):
            wait(3)
        from qgis.PyQt.QtWidgets import QScrollArea
        from qgis.gui import QgsExpressionBuilderWidget
        dialog.resize(1000, 760)
        wait(10)
        from qgis.gui import QgsCodeEditorExpression
        notes.append(f"{name}: expression widget classes: " + " | ".join(sorted({w.metaObject().className() for w in dialog.findChildren(QWidget) if "xpression" in w.metaObject().className()})))
        for ed in dialog.findChildren(QWidget):
            if ed.metaObject().className() == "QgsCodeEditorExpression":
                ed = sip.cast(ed, QgsCodeEditorExpression)
                ed.setText(KM)
                wait(20)
                for area in dialog.findChildren(QScrollArea):
                    if area.isVisible() and area.isAncestorOf(ed):
                        area.verticalScrollBar().setValue(ed.mapTo(area.widget(), ed.rect().topLeft()).y() - 60)
                notes.append(f"{name}: editor text set; labels now: " + " | ".join(labels_of(dialog)))
        builders = []
        notes.append(f"{name}: expression builders {len(builders)}; dialog size {dialog.width()}x{dialog.height()}")
        for b in builders:
            b.setExpressionText(KM)
            wait(10)
            notes.append(f"{name}: builder text set, preview label: " + " | ".join(labels_of(b)))
            for area in dialog.findChildren(QScrollArea):
                if area.isVisible() and area.isAncestorOf(b):
                    area.ensureWidgetVisible(b, 0, 0)
                    bar = area.verticalScrollBar()
                    bar.setValue(b.mapTo(area.widget(), b.rect().topLeft()).y() - 30)
        for _ in range(5):
            wait(3)
        notes.append(f"{name}: title '{dialog.windowTitle()}'; labels: " + " | ".join(labels_of(dialog)))
        notes.append(f"{name}: buttons: " + " | ".join(w.text() for w in dialog.findChildren(QAbstractButton) if w.isVisible() and w.text()))
        dialog.grab().save(str(s.OUT / f"{name}.png"))
        dialog.close()
    step.__name__ = "alg_" + name.replace("-", "_")
    return step


def run_algs():
    t = time.time()
    res = processing.run("native:fieldcalculator", {"INPUT": s.lb, "FIELD_NAME": "km", "FIELD_TYPE": 0, "FIELD_LENGTH": 0,
                                                     "FIELD_PRECISION": 0, "FORMULA": KM, "OUTPUT": "memory:"})
    s.calc = res["OUTPUT"]
    s.calc.setName("Calculated")
    res = processing.run("native:geometrybyexpression", {"INPUT": s.calc, "OUTPUT_GEOMETRY": 1, "WITH_Z": False, "WITH_M": False,
                                                          "EXPRESSION": LINE, "OUTPUT": str(DATA / "aftershocks.gpkg")})
    s.lines = QgsVectorLayer(res["OUTPUT"], "aftershocks", "ogr")
    notes.append(f"algorithms ran in {time.time() - t:.1f} s; calc {s.calc.featureCount()}, lines {s.lines.featureCount()}")
    QgsProject.instance().addMapLayer(s.calc)
    QgsProject.instance().addMapLayer(s.lines)
    root = QgsProject.instance().layerTreeRoot()
    root.findLayer(s.calc.id()).setItemVisibilityChecked(False)
    line = QgsLineSymbol.createSimple({"line_color": "#c8c8c8", "line_width": "0.3"})
    line.symbolLayer(0).setDataDefinedProperty(QgsSymbolLayer.Property.StrokeColor, QgsProperty.fromExpression(COLOUR))
    s.lines.setRenderer(QgsSingleSymbolRenderer(line))
    # lines under the points
    node = root.findLayer(s.lines.id())
    clone = node.clone()
    root.insertChildNode(root.children().index(root.findLayer(s.ms.id())) + 2, clone)
    node.parent().removeChildNode(node)
    settle(BOX)
    for _ in range(10):
        wait(5)
    iface.showAttributeTable(s.lines)
    wait(40)
    for d in QApplication.topLevelWidgets():
        if d.isVisible() and d.metaObject().className() == "QgsAttributeTableDialog":
            for tv in d.findChildren(QWidget):
                if tv.metaObject().className() == "QgsAttributeTableView":
                    cfg = s.lines.attributeTableConfig()
                    cols = cfg.columns()
                    keep = ("mag", "title", "main", "km")
                    for c in cols:
                        c.hidden = c.name not in keep
                        if c.name == "title":
                            c.width = 330
                    cfg.setColumns(cols)
                    s.lines.setAttributeTableConfig(cfg)
            wait(30)
            d.grab().save(str(s.OUT / "14-table.png"))
            d.close()
    s.snap("14-lines")


def layout():
    lay = QgsPrintLayout(QgsProject.instance())
    lay.initializeDefaults()
    lay.setName("Main shocks")
    QgsProject.instance().layoutManager().addLayout(lay)
    mp = QgsLayoutItemMap(lay)
    mp.attemptMove(QgsLayoutPoint(10, 30, QgsUnitTypes.LayoutMillimeters))
    mp.attemptResize(QgsLayoutSize(277, 160, QgsUnitTypes.LayoutMillimeters))
    mp.zoomToExtent(BOX)
    mp.setFrameEnabled(True)
    lay.addLayoutItem(mp)
    items = {}
    for name, text, y, size in (("title", TITLE, 8, 16), ("detail", DETAIL, 19, 11), ("foot", FOOT, 194, 8)):
        lab = QgsLayoutItemLabel(lay)
        lab.setText(text)
        fmt = lab.textFormat()
        fmt.setFont(QFont("Arial"))
        fmt.setSize(size)
        lab.setTextFormat(fmt)
        lab.attemptMove(QgsLayoutPoint(10, y, QgsUnitTypes.LayoutMillimeters))
        lab.attemptResize(QgsLayoutSize(277, 10, QgsUnitTypes.LayoutMillimeters))
        lab.setId(name)
        lay.addLayoutItem(lab)
        items[name] = lab
    atlas = lay.atlas()
    atlas.setCoverageLayer(s.ms)
    atlas.setEnabled(True)
    atlas.setSortFeatures(True)
    atlas.setSortExpression('"time"')
    atlas.setFilenameExpression("'main_shock_' || @atlas_featurenumber")
    mp.setAtlasDriven(True)
    mp.setAtlasScalingMode(QgsLayoutItemMap.Auto)
    designer = iface.openLayoutDesigner(lay)
    win = designer.window()
    win.resize(1400, 860)
    wait(30)
    feats = sorted(s.ms.getFeatures(), key=lambda f: f["time"])
    designer.setAtlasPreviewEnabled(True)
    wait(10)
    designer.setAtlasFeature(feats[1])
    wait(30)
    lay.setSelectedItem(items["detail"])
    wait(20)
    for dock in win.findChildren(QDockWidget):
        if dock.windowTitle() == "Item Properties":
            dock.show()
            dock.raise_()
    wait(30)
    designer.view().zoomFull()
    wait(40)
    notes.append("layout docks: " + " | ".join(f"{d.windowTitle()}={d.isVisible()}" for d in win.findChildren(QDockWidget)))
    notes.append("layout labels now: " + " || ".join(f"{k}: {v.currentText()!r}" for k, v in items.items()))
    notes.append("layout window labels: " + " | ".join(labels_of(win)[:80]))
    acts = sorted({a.text().replace("&", "") for a in win.findChildren(QAction) if a.text() and
                   any(k in a.text() for k in ("Atlas", "Label", "Map", "Export", "Preview"))})
    notes.append("layout actions: " + " | ".join(acts))
    for m in win.menuBar().actions():
        if m.menu():
            notes.append(f"layout menu {m.text().replace('&', '')}: " + " | ".join(x.text().replace("&", "") for x in m.menu().actions() if x.text()))
    win.grab().save(str(s.OUT / "14-layout.png"))
    lay.setSelectedItem(mp)
    wait(30)
    for dock in win.findChildren(QDockWidget):
        if dock.windowTitle() == "Item Properties":
            notes.append("map item checks: " + " | ".join(f"{w.text()}={w.isChecked()}" for w in dock.findChildren(QAbstractButton)
                                                       if w.text() and w.isCheckable()))
            notes.append("map item labels: " + " | ".join(labels_of(dock)))
            from qgis.PyQt.QtWidgets import QGroupBox
            notes.append("map item groups: " + " | ".join(f"{g.title()}={g.isChecked() if g.isCheckable() else '-'}"
                                                       for g in dock.findChildren(QGroupBox) if g.title()))
    for m in iface.mainWindow().menuBar().actions():
        if m.menu() and m.text().replace("&", "") in ("Project", "Processing"):
            notes.append(f"main menu {m.text().replace('&', '')}: " + " | ".join(x.text().replace("&", "") for x in m.menu().actions() if x.text()))
    for dock in win.findChildren(QDockWidget):
        if dock.windowTitle() == "Atlas":
            dock.show()
            dock.raise_()
            wait(20)
            notes.append("atlas dock labels: " + " | ".join(labels_of(dock)) + " || checks: " +
                         " | ".join(f"{w.text()}={w.isChecked()}" for w in dock.findChildren(QAbstractButton) if w.isVisible() and w.text() and w.isCheckable()))
            dock.grab().save(str(s.OUT / "14-atlas-dock.png"))
    out = s.WORK / "pages"
    out.mkdir(exist_ok=True)
    settings = QgsLayoutExporter.ImageExportSettings()
    settings.dpi = 100
    result, error = QgsLayoutExporter.exportToImage(atlas, str(out / "page.png"), "png", settings)
    pages = sorted(p.name for p in out.glob("*.png"))
    notes.append(f"export {result} {error} {pages}")
    for p in out.glob("*.png"):
        shutil.copy(p, s.OUT / f"14-{p.name}")
    win.close()


def write_notes():
    (s.OUT / "ch14-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


s.run("ch14", [s.light, setup, setup_style, more_layers,
               alg_dialog("14-fieldcalc", "native:fieldcalculator", {"FIELD_NAME": "km", "FIELD_TYPE": 0, "FORMULA": KM}),
               alg_dialog("14-geometry", "native:geometrybyexpression", {"OUTPUT_GEOMETRY": 1, "EXPRESSION": LINE}),
               write_notes, run_algs, write_notes, layout, write_notes])
