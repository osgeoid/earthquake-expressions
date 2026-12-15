"""Screenshots of Chapter 8: a geometry generator in the symbol settings, rings in degrees and in kilometres
around the strong earthquakes, and depth drawn as a line; the measure tool and the project ellipsoid.
Run with: python qgis/shoot.py ch08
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
    for name in ("earthquakes.csv", "indonesia.gpkg"):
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


def where():
    from qgis.PyQt.QtWidgets import QAction
    for a in iface.mainWindow().findChildren(QAction):
        if a.objectName() in ("mActionMeasure", "mActionMeasureArea", "mActionDuplicateLayer"):
            notes.append(f"action {a.objectName()} '{a.text()}' shortcut '{a.shortcut().toString()}'")
    p = QgsProject.instance()
    notes.append(f"new project: ellipsoid '{p.ellipsoid()}', distance units {p.distanceUnits()}, crs {p.crs().authid()}")


def degrees():
    s.rings = copy_layer("rings", '"longitude" >= 92 AND "mag" >= 7', "buffer($geometry, 100000)", "fill")
    settle(s.eq.extent())
    notes.append(f"rings layer: {s.rings.featureCount()} features")
    s.snap("08-degrees", iface.mapCanvas())


def rings():
    s.rings.renderer().symbol().symbolLayer(0).setGeometryExpression(RING_PLAIN)
    s.rings.triggerRepaint()
    iface.layerTreeView().refreshLayerSymbology(s.rings.id())
    settle(s.eq.extent())
    s.snap("08-rings")


def selector():
    """The symbol settings of the rings layer with the generator chosen."""
    from qgis.gui import QgsSymbolSelectorDialog
    from qgis.core import QgsStyle
    from qgis.PyQt.QtWidgets import QTreeView
    symbol = QgsMarkerSymbol.createSimple({"name": "circle"})
    symbol.changeSymbolLayer(0, generator(RING_PLAIN, "fill"))
    dialog = QgsSymbolSelectorDialog(symbol, QgsStyle.defaultStyle(), s.rings, iface.mainWindow())
    dialog.resize(900, 700)
    dialog.show()
    wait(10)
    tree = next(t for t in dialog.findChildren(QTreeView) if t.isVisible())
    model = tree.model()
    top = model.index(0, 0)
    rows = [str(model.index(r, 0, top).data()) for r in range(model.rowCount(top))]
    notes.append(f"symbol tree: {top.data()} > " + " | ".join(rows))
    write_notes()
    tree.setCurrentIndex(model.index(0, 0, top))
    wait(15)
    combos = [(c.objectName(), [c.itemText(i) for i in range(c.count())], c.currentText()) for c in dialog.findChildren(QComboBox) if c.isVisible()]
    notes.append("generator combos: " + " | ".join(f"{n}: {items[:14]} current '{cur}'" for n, items, cur in combos))
    notes.append("generator labels: " + " | ".join(w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 60))
    notes.append("generator buttons: " + " | ".join(f"{b.text() or b.toolTip()[:40]} [{b.objectName()}]" for b in dialog.findChildren(QAbstractButton) if b.isVisible()))
    dialog.grab().save(str(s.OUT / "08-generator.png"))
    dialog.close()


def measure():
    """Measure Line from the M9.1 of 2004 to its ring, due east."""
    from qgis.PyQt.QtCore import Qt, QPointF
    from qgis.PyQt.QtTest import QTest
    from qgis.core import QgsPointXY
    settle(ACEH)
    f = next(s.rings.getFeatures(QgsFeatureRequest(QgsExpression("\"id\" = 'official20041226005853450_30'"))))
    from qgis.core import QgsExpressionContext, QgsExpressionContextUtils
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(s.rings))
    context.setFeature(f)
    ring = QgsExpression(RING_PLAIN).evaluate(context)
    centre = f.geometry().asPoint()
    east = max(ring.vertices(), key=lambda v: v.x())
    notes.append(f"2004 centre {centre.x()}, {centre.y()}; ring vertex furthest east {east.x():.4f}, {east.y():.4f}")
    canvas = iface.mapCanvas()
    iface.actionMeasure().trigger()
    wait(10)
    t = canvas.getCoordinateTransform()
    a = t.transform(QgsPointXY(centre.x(), centre.y()))
    b = t.transform(QgsPointXY(east.x(), east.y()))
    vp = canvas.viewport()
    for pt, button in ((a, Qt.MouseButton.LeftButton), (b, Qt.MouseButton.LeftButton), (b, Qt.MouseButton.RightButton)):
        QTest.mouseMove(vp, QPoint(int(pt.x()), int(pt.y())))
        wait(3)
        QTest.mouseClick(vp, button, Qt.KeyboardModifier.NoModifier, QPoint(int(pt.x()), int(pt.y())))
        wait(5)
    wait(10)
    dialogs = [w for w in QApplication.topLevelWidgets() if w.isVisible() and w.metaObject().className() == "QgsMeasureDialog"]
    if dialogs:
        d = dialogs[0]
        texts = [w.text() for w in d.findChildren(QLabel) if w.isVisible() and w.text()]
        from qgis.PyQt.QtWidgets import QLineEdit
        edits = [w.text() for w in d.findChildren(QLineEdit) if w.isVisible()]
        combos = [c.currentText() for c in d.findChildren(QComboBox) if c.isVisible()]
        from qgis.PyQt.QtWidgets import QTreeWidget
        tables = []
        for tw in d.findChildren(QTreeWidget):
            for r in range(tw.topLevelItemCount()):
                it = tw.topLevelItem(r)
                tables.append(" / ".join(it.text(c) for c in range(tw.columnCount())))
        notes.append(f"measure dialog '{d.windowTitle()}': labels {texts}; edits {edits}; combos {combos}; rows {tables}")
        d.grab().save(str(s.OUT / "08-measure-dialog.png"))
    s.snap("08-measure", canvas)
    (s.OUT / "08-measure.json").write_text(json.dumps({"a": [a.x(), a.y()], "b": [b.x(), b.y()]}), encoding="utf-8")
    iface.actionPan().trigger()
    for d in dialogs:
        d.close()
    wait(5)


def sticks():
    s.rings.setSubsetString('"longitude" >= 92 AND "mag" >= 9.5')       # out of the way
    s.sticks = copy_layer("depth lines", '"longitude" >= 92 AND "mag" >= 6', STICK_PLAIN, "line")
    notes.append(f"depth lines layer: {s.sticks.featureCount()} features")
    settle(JAVA)
    s.snap("08-sticks", iface.mapCanvas())
    iface.layerTreeView().refreshLayerSymbology(s.sticks.id())
    wait(10)
    s.snap("08-sticks-window")


def write_notes():
    (s.OUT / "ch08-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


s.run("ch08", [s.light, where, setup, setup_style, degrees, rings, selector, measure, sticks, write_notes])
