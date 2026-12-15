"""Screenshots of Chapter 10: the province of an earthquake in the expression preview, the strong earthquakes inside
a province selected, earthquakes counted per province in the table of provinces, and the earthquakes placed against
the Slab2 surface.
Run with: python qgis/shoot.py ch10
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
    for name in ("earthquakes.csv", "indonesia.gpkg", "slab2_depth.tif"):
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
from qgis.core import QgsRasterLayer, QgsCategorizedSymbolRenderer as Cat  # noqa: E402
from qgis.gui import QgsCodeEditorExpression, QgsDualView, QgsFeaturePickerWidget  # noqa: E402
from qgis.PyQt.QtCore import Qt  # noqa: E402
from qgis.PyQt.QtTest import QTest  # noqa: E402
from qgis.PyQt.QtWidgets import QLineEdit, QTreeView  # noqa: E402

UTM = "'EPSG:' || (if($y < 0, 32700, 32600) + floor(($x + 180) / 6) + 1)"
SLAB = "raster_value('slab2_depth', 1, $geometry)"
WHERE = ("CASE\n  WHEN " + SLAB + " IS NULL THEN NULL\n"
         "  WHEN \"depth\" < -" + SLAB + " - 20 THEN 'above the slab'\n"
         "  WHEN \"depth\" > -" + SLAB + " + 20 THEN 'below the slab surface'\n"
         "  ELSE 'at the slab surface'\nEND")
SLAB_COLOURS = {"above the slab": "#2c7fb8", "at the slab surface": "#d7301f", "below the slab surface": "#54278f"}
SUNDA = QgsRectangle(93.0, -12.5, 125.0, 7.0)


def more_layers():
    s.steps = QgsVectorLayer(f"{DATA / 'indonesia.gpkg'}|layername=plate_steps", "plate_steps", "ogr")
    QgsProject.instance().addMapLayer(s.steps)
    s.steps.renderer().symbol().setColor(QColor("#333333"))
    s.slab = QgsRasterLayer(str(DATA / "slab2_depth.tif"), "slab2_depth")
    QgsProject.instance().addMapLayer(s.slab)
    QgsProject.instance().layerTreeRoot().findLayer(s.slab.id()).setItemVisibilityChecked(False)
    notes.append(f"layers: {[l.name() for l in QgsProject.instance().mapLayers().values()]}; slab bands {s.slab.bandCount()}")
    settle(s.eq.extent())


def calculator(name, layer, expression, place=None):
    def step():
        target = layer or s.eq
        iface.setActiveLayer(target)

        def look(dialog):
            dialog.resize(1000, 680)
            editor = sip.cast(find(dialog, "QgsCodeEditorExpression")[0], QgsCodeEditorExpression)
            editor.setText(expression)
            if place:
                picker = sip.cast(find(dialog, "QgsFeaturePickerWidget")[0], QgsFeaturePickerWidget)
                wait(30)
                combo = picker.findChild(QComboBox)
                combo.setFocus()
                combo.lineEdit().selectAll()
                QTest.keyClicks(combo.lineEdit(), place)
                wait(40)
                QTest.keyClick(combo.lineEdit(), Qt.Key.Key_Return)
                wait(30)
                f = picker.feature()
                notes.append(f"{name}: picker on '{f[target.displayExpression().strip(chr(34))] if f.isValid() else None}'")
            wait(40)
            labels = [w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 120]
            notes.append(f"{name}: expression {expression!r}; labels: " + " | ".join(labels))
            boxes = {}
            for w in dialog.findChildren(QWidget):
                if w.isVisible() and w.objectName() in ("mFeaturePickerWidget", "mExpressionPreviewWidget", "lblPreview"):
                    p = w.mapTo(dialog, QPoint(0, 0))
                    boxes[w.objectName()] = [p.x(), p.y(), w.width(), w.height()]
            (s.OUT / f"{name}.json").write_text(json.dumps(boxes, indent=1), encoding="utf-8")
        s.snap_dialog(name, lambda: iface.actionOpenFieldCalculator().trigger(), look)
    step.__name__ = "calc_" + name.replace("-", "_")
    return step


def select_m6():
    t = time.time()
    s.eq.selectByExpression("\"mag\" >= 6 AND overlay_within('provinces', cache:=true)")
    notes.append(f"selected M6+ in a province: {s.eq.selectedFeatureCount()} in {time.time() - t:.1f} s")
    settle(s.eq.extent())
    s.snap("10-selected")
    s.eq.removeSelection()


def province_table():
    s.prov.addExpressionField("array_length(overlay_contains('earthquakes', \"id\", cache:=true))", QgsField("quakes", QMetaType.Type.Int))
    s.prov.addExpressionField("array_max(overlay_contains('earthquakes', \"mag\", cache:=true))", QgsField("strongest", QMetaType.Type.Double))
    t = time.time()
    dialog = iface.showAttributeTable(s.prov)
    dialog.resize(760, 520)
    view = sip.cast(find(dialog, "QgsDualView")[0], QgsDualView)
    view.setSortExpression('"quakes"', Qt.SortOrder.DescendingOrder)
    for _ in range(240):
        wait(5)
        if time.time() - t > 20:
            break
    model = view.masterModel()
    rows = []
    for r in range(min(model.rowCount(), 6)):
        rows.append(" / ".join(str(model.index(r, c).data()) for c in range(model.columnCount())))
    notes.append(f"province table after {time.time() - t:.0f} s: " + " || ".join(rows))
    wait(20)
    dialog.grab().save(str(s.OUT / "10-provinces-table.png"))
    dialog.close()


def slab_map():
    layer = s.eq.clone()
    layer.setName("slab position")
    layer.setSubsetString('"longitude" >= 92')
    categories = [QgsRendererCategory(v, QgsMarkerSymbol.createSimple({"name": "circle", "color": c, "size": "1.2", "outline_style": "no"}), v)
                  for v, c in SLAB_COLOURS.items()]
    layer.setRenderer(Cat(WHERE, categories))
    layer.setLabelsEnabled(False)
    QgsProject.instance().addMapLayer(layer, False)
    QgsProject.instance().layerTreeRoot().insertLayer(0, layer)
    node = QgsProject.instance().layerTreeRoot().findLayer(layer.id())
    node.setCustomProperty("showFeatureCount", True)
    node.setExpanded(True)
    QgsProject.instance().layerTreeRoot().findLayer(s.eq.id()).setItemVisibilityChecked(False)
    layer.countSymbolFeatures()
    settle(SUNDA)
    for _ in range(60):
        wait(5)
    iface.layerTreeView().refreshLayerSymbology(layer.id())
    settle(SUNDA)
    model = iface.layerTreeView().layerTreeModel()
    index = model.node2index(node)
    notes.append("slab legend: " + " | ".join(str(model.index(r, 0, index).data()) for r in range(model.rowCount(index))))
    s.snap("10-slab")


def write_notes():
    (s.OUT / "ch10-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


s.run("ch10", [s.light, setup, setup_style, more_layers,
               calculator("10-within", None, "overlay_within('provinces', \"wadmpr\")", "36 km NW of Labuan Lombok"),
               calculator("10-first", None, "array_first(overlay_within('provinces', \"wadmpr\", cache:=true))", "36 km NW of Labuan Lombok"),
               write_notes, select_m6, write_notes, province_table, write_notes, slab_map, write_notes])
