"""Screenshots of Chapter 6: the depth map of Chapter 2 with sizes from magnitude, the Size Assistant, the size
legend, the drawing order, and a colour override the legend does not know about.
Run with: python qgis/shoot.py ch06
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
SIZE = 'coalesce(scale_polynomial("mag", 4.5, 9.1, 1, 8, 0.5), 0)'
COLOUR = "ramp_color('Viridis', scale_linear(\"depth\", 0, 300, 0, 1))"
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


def symbology():
    """The Symbology page: where the Symbol button, Advanced and Layer Rendering are."""
    def look(dialog):
        dialog.resize(900, 720)
        lw = dialog.findChild(QListWidget)
        pages = [lw.item(i).text() for i in range(lw.count())]
        lw.setCurrentRow(pages.index("Symbology"))
        wait(10)
        buttons = [(b.text(), b.objectName(), b.metaObject().className()) for b in dialog.findChildren(QAbstractButton)
                   if b.isVisible() and (b.text() or b.objectName())]
        notes.append("symbology buttons: " + " | ".join(f"{t} [{n} {c}]" for t, n, c in buttons if t or "ymbol" in n))
        notes.append("symbology labels: " + " | ".join(w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 50))
        boxes = [w for w in dialog.findChildren(QWidget) if w.isVisible() and w.metaObject().className().endswith("GroupBox")]
        notes.append("symbology group boxes: " + " | ".join(f"{w.title()} [{w.objectName()}, checkable {w.isCheckable()}]" for w in boxes))
        advanced = next((b for b in dialog.findChildren(QAbstractButton) if b.isVisible() and b.text().replace("&", "") == "Advanced"), None)
        if advanced and advanced.menu():
            notes.append("Advanced menu: " + " | ".join(a.text() for a in advanced.menu().actions() if a.text()))
        rendering = [w for w in dialog.findChildren(QWidget) if w.isVisible() and "order" in (getattr(w, "text", lambda: "")() or "").lower()]
        notes.append("order widgets: " + " | ".join(f"{w.text()} [{w.objectName()} {w.metaObject().className()}]" for w in rendering))
        from qgis.gui import QgsCollapsibleGroupBox
        from qgis.PyQt import sip
        group = sip.cast(dialog.findChild(QWidget, "mLayerRenderingGroupBox"), QgsCollapsibleGroupBox)
        group.setCollapsed(False)
        wait(5)
        notes.append("Layer Rendering contents: " + " | ".join(f"{w.text()} [{w.objectName()}]" for w in group.findChildren(QAbstractButton) if w.isVisible() and w.text()))
        symbol_button = next(b for b in dialog.findChildren(QAbstractButton) if b.isVisible() and b.metaObject().className() == "QgsSymbolButton")
        from qgis.gui import QgsSymbolButton
        from qgis.PyQt import sip
        sb = sip.cast(symbol_button, QgsSymbolButton)
        new = sb.symbol().clone()
        new.setColor(QColor("#808080"))
        new.setDataDefinedSize(QgsProperty.fromExpression('"mag"'))
        sb.setSymbol(new)
        wait(5)
        widget = next(w for w in dialog.findChildren(QWidget) if w.metaObject().className() == "QgsCategorizedSymbolRendererWidget")
        from qgis.gui import QgsCategorizedSymbolRendererWidget
        r = sip.cast(widget, QgsCategorizedSymbolRendererWidget).renderer()
        notes.append("after changing the Symbol button (grey, size \"mag\"): " + " | ".join(
            f"{c.value()} {c.symbol().color().name()} size {c.symbol().dataDefinedSize().asExpression()}" for c in r.categories()))
        group.setCollapsed(True)
        wait(5)
        p = symbol_button.mapTo(dialog, QPoint(0, 0))
        adv = advanced.mapTo(dialog, QPoint(0, 0)) if advanced else QPoint(0, 0)
        (s.OUT / "06-symbology.json").write_text(json.dumps({
            "symbol": [p.x(), p.y(), symbol_button.width(), symbol_button.height()],
            "advanced": [adv.x(), adv.y(), advanced.width() if advanced else 0, advanced.height() if advanced else 0]}), encoding="utf-8")
    s.snap_dialog("06-symbology", lambda: iface.showLayerProperties(s.eq), look)


def selector():
    """The symbol settings the Symbol button opens: the Size box and its data-defined button."""
    from qgis.gui import QgsSymbolSelectorDialog
    from qgis.core import QgsStyle
    symbol = s.eq.renderer().sourceSymbol().clone()
    symbol.setDataDefinedSize(QgsProperty.fromExpression('"mag"'))
    dialog = QgsSymbolSelectorDialog(symbol, QgsStyle.defaultStyle(), s.eq, iface.mainWindow())
    dialog.resize(820, 640)
    dialog.show()
    wait(10)
    buttons = [b for b in dialog.findChildren(QAbstractButton) if b.isVisible() and b.metaObject().className() == "QgsPropertyOverrideButton"]
    notes.append("override buttons in the symbol dialog: " + " | ".join(f"{b.objectName()} tip '{b.toolTip()[:60]}'" for b in buttons))
    size_button = next(b for b in buttons if "size" in b.objectName().lower())
    labels = [w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 40]
    notes.append("symbol dialog labels: " + " | ".join(labels))

    def read_menu():
        menu = QApplication.activePopupWidget()
        if menu is not None:
            notes.append("data-defined size menu: " + " | ".join(a.text() for a in menu.actions() if a.text()))
            menu.close()
    QTimer.singleShot(1500, read_menu)
    size_button.click()
    wait(25)
    p = size_button.mapTo(dialog, QPoint(0, 0))
    (s.OUT / "06-selector.json").write_text(json.dumps({"size": [p.x(), p.y(), size_button.width(), size_button.height()]}), encoding="utf-8")
    dialog.grab().save(str(s.OUT / "06-selector.png"))
    dialog.close()


def assistant():
    """The Size Assistant, as the menu of the Size button opens it."""
    from qgis.gui import QgsPropertyAssistantWidget
    from qgis.PyQt.QtWidgets import QDoubleSpinBox, QToolButton
    prop = QgsProperty.fromField("mag")
    definition = QgsSymbolLayer.propertyDefinitions()[QgsSymbolLayer.Property.Size]
    dialog = QDialog(iface.mainWindow())
    dialog.setWindowTitle("Size Assistant")
    layout = QVBoxLayout(dialog)
    widget = QgsPropertyAssistantWidget(dialog, definition, prop, s.eq)
    layout.addWidget(widget)
    dialog.resize(760, 560)
    dialog.show()
    wait(10)
    combos = [(c.objectName(), [c.itemText(i) for i in range(c.count())], c.currentText()) for c in dialog.findChildren(QComboBox) if c.isVisible()]
    notes.append("assistant combos: " + " | ".join(f"{n}: {items} current '{cur}'" for n, items, cur in combos))
    spins = [(w.objectName(), w.value()) for w in dialog.findChildren(QDoubleSpinBox) if w.isVisible()]
    notes.append("assistant spin boxes before fetch: " + str(spins))
    notes.append("assistant labels: " + " | ".join(w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 50))
    fetch = [b for b in dialog.findChildren(QToolButton) if b.isVisible()]
    notes.append("assistant tool buttons: " + " | ".join(f"{b.objectName()} '{b.toolTip()}'" for b in fetch))
    every = [b for b in dialog.findChildren(QAbstractButton) if b.isVisible()]
    notes.append("assistant buttons: " + " | ".join(f"{b.metaObject().className()} {b.objectName()} tip '{b.toolTip()}' at {b.mapTo(dialog, QPoint(0, 0)).x()},{b.mapTo(dialog, QPoint(0, 0)).y()}" for b in every))
    refresh = next(b for b in every if "fetch" in b.toolTip().lower() or b.objectName() == "computeValuesButton")
    refresh.click()
    wait(10)
    spins = {w.objectName(): w for w in dialog.findChildren(QDoubleSpinBox) if w.isVisible()}
    notes.append(f"after the unnamed button: values {spins['minValueSpinBox'].value()} to {spins['maxValueSpinBox'].value()}")
    spins["maxSizeSpinBox"].setValue(8)
    spins["minSizeSpinBox"].setValue(1)
    combo = dialog.findChild(QComboBox, "scaleMethodComboBox")
    for i in range(combo.count()):
        combo.setCurrentIndex(i)
        wait(3)
        out = QgsProperty(prop)
        widget.updateProperty(out)
        exp = dialog.findChild(QDoubleSpinBox, "exponentSpinBox")
        notes.append(f"method {combo.itemText(i)}: exponent box visible {exp.isVisible()} value {exp.value()} -> {out.asExpression()}")
    combo.setCurrentIndex(combo.findText("Exponential"))
    wait(3)
    dialog.findChild(QDoubleSpinBox, "exponentSpinBox").setValue(2)
    wait(10)
    spins = [(w.objectName(), w.value()) for w in dialog.findChildren(QDoubleSpinBox) if w.isVisible()]
    notes.append("assistant spin boxes after fetch, Area, 1 to 8: " + str(spins))
    out = QgsProperty(prop)
    widget.updateProperty(out)
    notes.append("assistant writes: " + out.asExpression())
    dialog.grab().save(str(s.OUT / "06-assistant.png"))
    dialog.close()


def size_mag():
    """Size from "mag" alone: 4.5 to 9.1 mm."""
    renderer = s.eq.renderer().clone()
    for i, c in enumerate(renderer.categories()):
        sym = c.symbol().clone()
        sym.setDataDefinedSize(QgsProperty.fromExpression('"mag"'))
        renderer.updateCategorySymbol(i, sym)
    s.eq.setRenderer(renderer)
    refresh_legend()
    s.snap("06-size-mag")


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


def map_final():
    s.snap("06-final")
    canvas = iface.mapCanvas()
    e = canvas.extent()
    (s.OUT / "06-final-extent.json").write_text(json.dumps([e.xMinimum(), e.yMinimum(), e.xMaximum(), e.yMaximum()]), encoding="utf-8")


def order_dialog():
    from qgis.gui import QgsOrderByDialog
    dialog = QgsOrderByDialog(s.eq, iface.mainWindow())
    dialog.setOrderBy(QgsFeatureRequest.OrderBy([QgsFeatureRequest.OrderByClause('"mag"', False)]))
    dialog.resize(640, 260)
    dialog.show()
    wait(10)
    notes.append(f"order dialog title '{dialog.windowTitle()}'; header: "
                 + " | ".join(str(dialog.findChild(QWidget, "mOrderByTableWidget").horizontalHeaderItem(i).text())
                              for i in range(dialog.findChild(QWidget, "mOrderByTableWidget").columnCount())))
    dialog.grab().save(str(s.OUT / "06-order-dialog.png"))
    dialog.close()


def size_legend_dialog():
    from qgis.gui import QgsDataDefinedSizeLegendWidget
    renderer = s.eq.renderer()
    prop = renderer.sourceSymbol().dataDefinedSize()
    dialog = QDialog(iface.mainWindow())
    dialog.setWindowTitle("Data-defined Size Legend")
    layout = QVBoxLayout(dialog)
    widget = QgsDataDefinedSizeLegendWidget(renderer.dataDefinedSizeLegend(), prop, renderer.sourceSymbol().clone(), iface.mapCanvas())
    layout.addWidget(widget)
    dialog.resize(700, 520)
    dialog.show()
    wait(10)
    notes.append("size legend widget: radio/check " + " | ".join(f"{b.text()} checked {b.isChecked()}" for b in dialog.findChildren(QAbstractButton) if b.isVisible() and b.text())
                 + "; labels " + " | ".join(w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text()))
    dialog.grab().save(str(s.OUT / "06-size-legend.png"))
    dialog.close()


def colour_override():
    """A colour from an expression: the map follows it, the legend does not."""
    renderer = s.eq.renderer().clone()
    for i, c in enumerate(renderer.categories()):
        sym = c.symbol().clone()
        sym.symbolLayer(0).setDataDefinedProperty(QgsSymbolLayer.Property.FillColor, QgsProperty.fromExpression(COLOUR))
        renderer.updateCategorySymbol(i, sym)
    s.eq.setRenderer(renderer)
    refresh_legend()
    s.snap("06-colour-override")
    notes.append("legend with the colour override: " + legend_rows())
    renderer = s.eq.renderer().clone()
    for i, c in enumerate(renderer.categories()):
        sym = c.symbol().clone()
        sym.symbolLayer(0).setDataDefinedProperty(QgsSymbolLayer.Property.FillColor, QgsProperty())
        renderer.updateCategorySymbol(i, sym)
    s.eq.setRenderer(renderer)
    refresh_legend()


def write_notes():
    (s.OUT / "ch06-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


s.run("ch06", [s.light, setup, symbology, selector, assistant, size_mag, apply_style, map_final,
               order_dialog, size_legend_dialog, colour_override, write_notes])
