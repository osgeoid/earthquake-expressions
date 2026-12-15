"""Screenshots of Chapter 15: the Function Editor with the function compass_degrees, its help in the expression
dialog, and lines from each event of Lombok 2018 to the town its USGS place text names, placed by the function.
Run with: python qgis/shoot.py ch15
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
from qgis.core import QgsSingleSymbolRenderer, QgsLineSymbol, QgsGeometryGeneratorSymbolLayer  # noqa: E402
from qgis.gui import QgsExpressionBuilderDialog, QgsCodeEditorPython, QgsExpressionPreviewWidget  # noqa: E402
from qgis.PyQt.QtWidgets import QTabWidget, QScrollArea  # noqa: E402
from qgis.PyQt.QtCore import QModelIndex  # noqa: E402
from qgis.core import Qgis  # noqa: E402

CODE = (Path(os.environ["SHOT_LIB"]) / "functions" / "earthquakes.py").read_text(encoding="utf-8")
UTM = "'EPSG:' || (if($y < 0, 32700, 32600) + floor(($x + 180) / 6) + 1)"
TOWN = ("with_variable('utm', " + UTM + ",\n"
        "with_variable('km', to_real(regexp_substr(\"place\", '^([0-9.]+) km')),\n"
        "with_variable('dir', regexp_substr(\"place\", ' km ([NSEW]+) of '),\n"
        "  transform(project(transform($geometry, 'EPSG:4326', @utm),\n"
        "                    @km * 1000, radians(compass_degrees(@dir) + 180)),\n"
        "            @utm, 'EPSG:4326'))))")
LINE = "make_line($geometry, " + TOWN + ")"
PREVIEW = "compass_degrees(regexp_substr(\"place\", ' km ([NSEW]+) of '))"
BOX = QgsRectangle(115.75, -8.75, 116.95, -8.05)


def labels_of(w, limit=160):
    return [x.text() for x in w.findChildren(QLabel) if x.isVisible() and x.text() and len(x.text()) < limit]


def more_layers():
    s.lb = QgsVectorLayer(str(DATA / "lombok_2018.geojson"), "lombok_2018", "ogr")
    QgsProject.instance().addMapLayer(s.lb)
    s.lb.setDisplayExpression('"title"')
    QgsProject.instance().layerTreeRoot().findLayer(s.eq.id()).setItemVisibilityChecked(False)
    s.lb.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple(
        {"name": "circle", "color": "#333333", "size": "1.6", "outline_color": "#ffffff", "outline_width": "0.2"})))
    iface.setActiveLayer(s.lb)
    settle(BOX)


def builder_dialog():
    dlg = QgsExpressionBuilderDialog(s.lb, "", iface.mainWindow())
    dlg.resize(1100, 720)
    dlg.show()
    wait(30)
    return dlg


def function_editor():
    dlg = builder_dialog()
    b = dlg.expressionBuilder()
    tabs = [t for t in b.findChildren(QTabWidget) if t.count() >= 2]
    notes.append("builder tabs: " + " || ".join(" | ".join(t.tabText(i) for i in range(t.count())) for t in tabs))
    for t in tabs:
        for i in range(t.count()):
            if t.tabText(i).replace("&", "") == "Function Editor":
                t.setCurrentIndex(i)
    wait(20)
    notes.append("function editor buttons: " + " | ".join(f"{w.objectName()}='{w.text()}' tip '{w.toolTip()}'"
                                                       for w in b.findChildren(QAbstractButton) if w.isVisible()))
    notes.append("function editor files before: " + " | ".join(
        lw.item(i).text() for lw in b.findChildren(QListWidget) if lw.isVisible() for i in range(lw.count())))
    b.newFunctionFile("earthquakes")
    wait(20)
    eds = [sip.cast(w, QgsCodeEditorPython) for w in b.findChildren(QWidget) if w.metaObject().className() == "QgsCodeEditorPython"]
    notes.append(f"python editors: {len(eds)}; template of a new file starts: {eds[0].text()[:400]!r}" if eds else "no python editor")
    eds = [e for e in eds if e.isVisible()] or eds
    notes.append(f"visible python editors: {len(eds)}")
    eds[0].setText(CODE)
    wait(10)
    run = [w for w in b.findChildren(QAbstractButton) if w.objectName() == "btnRun"]
    notes.append(f"save buttons: {[(w.text(), w.toolTip()) for w in run]}")
    run[0].click()
    wait(30)
    notes.append("function editor files after: " + " | ".join(
        lw.item(i).text() for lw in b.findChildren(QListWidget) if lw.isVisible() for i in range(lw.count())))
    folder = Path(QgsApplication.qgisSettingsDirPath()) / "python" / "expressions"
    notes.append(f"files in <profile>/python/expressions: {sorted(p.name for p in folder.glob('*'))}")
    notes.append("labels: " + " | ".join(labels_of(dlg)))
    for w in b.findChildren(QAbstractButton):
        if w.objectName() in ("btnNewFile", "btnRemoveFile") and w.isVisible():
            notes.append(f"{w.objectName()} at {w.mapTo(dlg, w.rect().center()).x()},{w.mapTo(dlg, w.rect().center()).y()}")
    dlg.grab().save(str(s.OUT / "15-function-editor.png"))
    for t in tabs:
        t.setCurrentIndex(0)
    wait(10)
    b.setExpressionText(PREVIEW)
    tree = b.expressionTree()
    tree.setSearchText("compass")
    wait(20)
    tree.expandAll()
    model = tree.model()
    def walk(parent):
        for r in range(model.rowCount(parent)):
            idx = model.index(r, 0, parent)
            if model.data(idx) == "compass_degrees":
                return idx
            found = walk(idx)
            if found is not None:
                return found
    idx = walk(QModelIndex())
    notes.append(f"tree item found: {idx is not None}; groups shown: " + " | ".join(
        str(model.data(model.index(r, 0))) for r in range(model.rowCount())))
    if idx is not None:
        tree.setCurrentIndex(idx)
    wait(20)
    target = next(f for f in s.lb.getFeatures() if f["id"] == "us1000g3ub")
    for pw in b.findChildren(QgsExpressionPreviewWidget):
        pw.setCurrentFeature(target)
    wait(30)
    notes.append("help and preview labels: " + " | ".join(labels_of(dlg, 400)))
    from qgis.PyQt.QtWidgets import QTextBrowser
    for tb in dlg.findChildren(QTextBrowser):
        if tb.isVisible():
            notes.append("help text: " + tb.toPlainText().replace("\n", " / ")[:600])
    dlg.grab().save(str(s.OUT / "15-function-help.png"))
    write_notes()

    def close_modal():
        m = QApplication.activeModalWidget()
        if m is not None:
            notes.append(f"modal on close: {m.windowTitle()!r}: " + " | ".join(labels_of(m, 400)) + " || buttons " +
                         " | ".join(w.text() for w in m.findChildren(QAbstractButton) if w.text()))
            m.grab().save(str(s.OUT / "15-close-prompt.png"))
            m.reject() if hasattr(m, "reject") else m.close()
    for delay in (1500, 4000, 8000):
        QTimer.singleShot(delay, close_modal)
    dlg.reject()
    wait(100)


def towns():
    sym = QgsLineSymbol.createSimple({"line_color": "#d7301f", "line_width": "0.25"})
    gen = QgsGeometryGeneratorSymbolLayer.create({"geometryModifier": LINE, "SymbolType": "Line"})
    gen.setSymbolType(Qgis.SymbolType.Line)
    gen.setSubSymbol(sym)
    marker = s.lb.renderer().symbol().clone()
    marker.appendSymbolLayer(gen)
    s.lb.setRenderer(QgsSingleSymbolRenderer(marker))
    s.lb.triggerRepaint()
    settle(BOX)
    for _ in range(10):
        wait(5)
    s.snap("15-towns")


def write_notes():
    (s.OUT / "ch15-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


s.run("ch15", [s.light, setup, setup_style, more_layers, function_editor, write_notes, towns, write_notes])
