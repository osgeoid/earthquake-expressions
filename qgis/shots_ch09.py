"""Screenshots of Chapter 9: the Temporal page of the layer properties, the Temporal Controller, frames of the
Lombok sequence of 2018 with an earthquake as an instant and as 30 days, fading by age, and the date of the frame
in a title on the map.
Run with: python qgis/shoot.py ch09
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



from qgis.core import Qgis, QgsDateTimeRange, QgsInterval  # noqa: E402
from qgis.PyQt.QtCore import QDate, QDateTime, QTime, Qt  # noqa: E402
from qgis.PyQt.QtWidgets import QDockWidget, QPlainTextEdit, QSlider, QSpinBox, QTextEdit  # noqa: E402

AREA = QgsRectangle(115.85, -8.75, 117.05, -7.95)
START, END = '"time"', "\"time\" + to_interval('30 days')"
FADE = "set_color_part(@symbol_color, 'alpha', scale_linear(day(@map_end_time - \"time\"), 0, 30, 255, 40))"
TITLE = "[% format_date(@map_start_time, 'd MMMM yyyy') %]"
FRAME = 49                                     # 1 July + 49 days = 19 August


def visible_text(dialog):
    labels = [w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 60]
    combos = [f"{c.objectName()}: {[c.itemText(i) for i in range(c.count())][:14]} current '{c.currentText()}'"
              for c in dialog.findChildren(QComboBox) if c.isVisible()]
    buttons = [f"{b.metaObject().className()} '{b.text()}' tip '{b.toolTip()[:60]}' [{b.objectName()}]"
               for b in dialog.findChildren(QAbstractButton) if b.isVisible() and (b.text() or b.toolTip())]
    return labels, combos, buttons


def layers():
    s.rings = copy_layer("rings", '"longitude" >= 92 AND "mag" >= 7', RING_PLAIN, "fill")
    s.sticks = copy_layer("depth lines", '"longitude" >= 92 AND "mag" >= 6', STICK_PLAIN, "line")
    root = QgsProject.instance().layerTreeRoot()
    for layer in (s.rings, s.sticks):
        root.findLayer(layer.id()).setItemVisibilityChecked(False)
    settle(AREA)


def temporal_page():
    def look(dialog):
        dialog.resize(900, 640)
        lw = dialog.findChild(QListWidget, "mOptionsListWidget")
        pages = [lw.item(i).text() for i in range(lw.count())]
        notes.append("property pages: " + " | ".join(pages))
        lw.setCurrentRow(pages.index("Temporal"))
        wait(10)
        from qgis.PyQt.QtWidgets import QGroupBox
        groups = [g for g in dialog.findChildren(QGroupBox) if g.isVisible()]
        notes.append("temporal groups: " + " | ".join(f"'{g.title()}' checkable {g.isCheckable()} [{g.objectName()}]" for g in groups))
        for g in groups:
            if g.isCheckable():
                g.setChecked(True)
        wait(5)
        labels, combos, buttons = visible_text(dialog)
        notes.append("temporal combos: " + " | ".join(combos))
        mode = next(c for c in dialog.findChildren(QComboBox) if c.isVisible() and any("Single Field" in c.itemText(i) for i in range(c.count())))
        mode.setCurrentIndex([mode.itemText(i) for i in range(mode.count())].index(next(t for t in (mode.itemText(i) for i in range(mode.count())) if t.startswith("Single Field"))))
        wait(5)
        labels, combos, buttons = visible_text(dialog)
        notes.append("temporal single field labels: " + " | ".join(labels))
        notes.append("temporal single field combos: " + " | ".join(combos))
        notes.append("temporal checkboxes: " + " | ".join(b for b in buttons if b.startswith("QCheckBox")))
        dialog.grab().save(str(s.OUT / "09-temporal-field.png"))
        expr = next(t for t in (mode.itemText(i) for i in range(mode.count())) if "Expressions" in t)
        mode.setCurrentIndex([mode.itemText(i) for i in range(mode.count())].index(expr))
        wait(5)
        from qgis.gui import QgsFieldExpressionWidget, QgsExpressionLineEdit
        edits = [w for w in dialog.findChildren(QWidget) if w.isVisible() and w.metaObject().className() in ("QgsFieldExpressionWidget", "QgsExpressionLineEdit")]
        notes.append("expression widgets: " + " | ".join(f"{w.metaObject().className()} [{w.objectName()}]" for w in edits))
        for w, text in zip(edits, (START, END)):
            w.setExpression(text)
        wait(5)
        labels, combos, buttons = visible_text(dialog)
        notes.append("temporal expressions labels: " + " | ".join(labels))
    s.snap_dialog("09-temporal-expressions", lambda: iface.showLayerProperties(s.eq), look)


def instant():
    tp = s.eq.temporalProperties()
    tp.setIsActive(True)
    tp.setMode(Qgis.VectorTemporalMode.FeatureDateTimeInstantFromField)
    tp.setStartField("time")
    s.eq.triggerRepaint()


def controller():
    from qgis.PyQt.QtWidgets import QAction
    for a in iface.mainWindow().findChildren(QAction):
        if "emporal" in a.objectName() or a.text().replace("&", "").startswith("Temporal"):
            notes.append(f"action {a.objectName()} '{a.text()}' shortcut '{a.shortcut().toString()}' tip '{a.toolTip()}'")
    dock = next(d for d in iface.mainWindow().findChildren(QDockWidget) if "emporal" in d.objectName() or "Temporal" in d.windowTitle())
    notes.append(f"dock '{dock.windowTitle()}' [{dock.objectName()}]")
    dock.show()
    dock.raise_()
    iface.mainWindow().resizeDocks([dock], [95], Qt.Orientation.Vertical)
    wait(10)
    s.dock = dock
    labels, combos, buttons = visible_text(dock)
    notes.append("controller buttons: " + " | ".join(buttons))
    animated = next(b for b in dock.findChildren(QAbstractButton) if b.isVisible() and "nimated" in b.toolTip())
    animated.click()
    wait(10)
    labels, combos, buttons = visible_text(dock)
    notes.append("animated labels: " + " | ".join(labels))
    notes.append("animated combos: " + " | ".join(combos))
    notes.append("animated buttons: " + " | ".join(buttons))
    from qgis.gui import QgsDateTimeEdit
    edits = [w for w in dock.findChildren(QWidget) if w.isVisible() and w.metaObject().className() in ("QgsDateTimeEdit", "QDateTimeEdit")]
    notes.append("date edits: " + " | ".join(f"[{w.objectName()}] '{w.text()}'" for w in edits))
    start = next(w for w in edits if "tart" in w.objectName())
    end = next(w for w in edits if "nd" in w.objectName())
    notes.append(f"date edit spec before: {start.dateTime().timeSpec()} '{start.text()}'")
    a, b = QDateTime(QDate(2018, 7, 1), QTime(0, 0)), QDateTime(QDate(2018, 10, 1), QTime(0, 0))
    a.setTimeSpec(Qt.TimeSpec.UTC)                 # the edits show UTC: typing 2018-07-01 00:00:00 means this
    b.setTimeSpec(Qt.TimeSpec.UTC)
    start.setDateTime(a)
    end.setDateTime(b)
    notes.append(f"date edits after: '{start.text()}' to '{end.text()}'")
    step = next(c for c in dock.findChildren(QComboBox) if c.isVisible() and any(c.itemText(i).lower().startswith("day") for i in range(c.count())))
    step.setCurrentIndex(next(i for i in range(step.count()) if step.itemText(i).lower().startswith("day")))
    spin = [w for w in dock.findChildren(QWidget) if w.isVisible() and w.metaObject().className() in ("QgsDoubleSpinBox", "QDoubleSpinBox", "QSpinBox", "QgsSpinBox")]
    notes.append("spin boxes: " + " | ".join(f"[{w.objectName()}] {w.value()}" for w in spin))
    for w in spin:
        if "tep" in w.objectName():
            w.setValue(1)
    wait(10)
    nav = iface.mapCanvas().temporalController()
    notes.append(f"frames {nav.totalFrameCount()}, duration {nav.frameDuration()}, extents {nav.temporalExtents().begin().toString(Qt.DateFormat.ISODate)} to "
                 f"{nav.temporalExtents().end().toString(Qt.DateFormat.ISODate)}, spec {nav.temporalExtents().begin().timeSpec()}")
    slider = next(w for w in dock.findChildren(QSlider) if w.isVisible())
    slider.setValue(FRAME)
    wait(10)
    r = nav.dateTimeRangeForFrameNumber(nav.currentFrameNumber())
    notes.append(f"frame {nav.currentFrameNumber()}: {r.begin().toString(Qt.DateFormat.ISODate)} to {r.end().toString(Qt.DateFormat.ISODate)}, "
                 f"spec {r.begin().timeSpec()}, includes end {r.includeEnd()}; canvas range {iface.mapCanvas().temporalRange().begin().toString(Qt.DateFormat.ISODate)}")
    notes.append("frame labels: " + " | ".join(visible_text(dock)[0]))
    settle(AREA)
    s.snap("09-instant")
    where_shocks("09-instant")
    s.snap("09-controller", dock)


def where_shocks(name):
    """Window pixels of the two M6.9, for the marks."""
    c = iface.mapCanvas()
    origin = c.mapTo(iface.mainWindow(), QPoint(0, 0))
    out = {}
    for key, (x, y) in {"5 August": (116.4375, -8.2581), "19 August": (116.6272, -8.3190)}.items():
        p = c.getCoordinateTransform().transform(x, y)
        out[key] = [origin.x() + p.x(), origin.y() + p.y()]
    (s.OUT / f"{name}-shocks.json").write_text(json.dumps(out), encoding="utf-8")


def thirty_days():
    tp = s.eq.temporalProperties()
    tp.setMode(Qgis.VectorTemporalMode.FeatureDateTimeStartAndEndFromExpressions)
    tp.setStartExpression(START)
    tp.setEndExpression(END)
    s.eq.triggerRepaint()
    settle(AREA)
    s.snap("09-thirty")
    where_shocks("09-thirty")


def fade():
    renderer = s.eq.renderer().clone()
    for i, c in enumerate(renderer.categories()):
        sym = c.symbol().clone()
        sym.symbolLayer(0).setDataDefinedProperty(QgsSymbolLayer.Property.FillColor, QgsProperty.fromExpression(FADE))
        renderer.updateCategorySymbol(i, sym)
    s.eq.setRenderer(renderer)
    s.eq.triggerRepaint()
    settle(AREA)
    s.snap("09-fade")


def title():
    from qgis.PyQt.QtWidgets import QAction
    action = next(a for a in iface.mainWindow().findChildren(QAction) if a.objectName() == "mActionDecorationTitle")
    notes.append(f"title action '{action.text()}' in menu path View > Decorations")

    def look(dialog):
        labels, combos, buttons = visible_text(dialog)
        notes.append("title dialog labels: " + " | ".join(labels))
        notes.append("title dialog buttons: " + " | ".join(buttons))
        box = next(w for w in dialog.findChildren(QWidget) if w.isVisible() and isinstance(w, (QTextEdit, QPlainTextEdit)))
        box.setPlainText(TITLE)
        from qgis.PyQt.QtWidgets import QGroupBox
        for g in dialog.findChildren(QGroupBox):
            if g.isCheckable():
                g.setChecked(True)
        for b in dialog.findChildren(QAbstractButton):
            if b.metaObject().className() == "QCheckBox" and "nable" in b.text():
                b.setChecked(True)
        wait(5)
        dialog.grab().save(str(s.OUT / "09-title-dialog.png"))
        apply = [b for b in dialog.findChildren(QAbstractButton) if b.text().replace("&", "") == "Apply"]
        notes.append(f"apply buttons {len(apply)}")
        for b in apply:
            b.click()
        wait(10)
    s.snap_dialog("09-title-dialog-raw", lambda: action.trigger(), look)


def titled():
    settle(AREA)
    s.snap("09-title")


def write_notes():
    (s.OUT / "ch09-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


def save_early():
    write_notes()


s.run("ch09", [s.light, setup, setup_style, layers, temporal_page, save_early, instant, controller, save_early,
               thirty_days, fade, save_early, title, titled, write_notes])
