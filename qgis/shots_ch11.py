"""Screenshots of Chapter 11: the list of products of an event as an array, the main shock of each event of the
Lombok sequence, the relation from the main shocks to their aftershocks in Project Properties and in the form of a
main shock, the main shocks with arrays of their aftershocks in the attribute table, and the slab nearest to each
earthquake.
Run with: python qgis/shoot.py ch11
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
    for name in ("earthquakes.csv", "indonesia.gpkg", "slab2_depth.tif", "lombok_2018.geojson"):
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
from qgis.core import QgsRasterLayer, QgsRelation, QgsCategorizedSymbolRenderer as Cat  # noqa: E402
from qgis.gui import QgsAttributeDialog, QgsAttributeEditorContext, QgsCodeEditorExpression, QgsDualView, QgsFeaturePickerWidget  # noqa: E402
from qgis.PyQt.QtCore import Qt  # noqa: E402
from qgis.PyQt.QtTest import QTest  # noqa: E402

MAIN = ("array_last(aggregate('lombok_2018', 'array_agg', \"id\",\n"
        "  filter:=\"mag\" >= 6 AND \"time\" <= attribute(@parent, 'time'), order_by:=\"time\"))")
MAIN_ARRAY = ("aggregate('lombok_2018', 'array_agg', \"id\",\n"
              "  filter:=\"mag\" >= 6 AND \"time\" <= attribute(@parent, 'time'), order_by:=\"time\")")
TYPES = "array_filter(string_to_array(\"types\", ','), @element <> '')"
BANDS = "array_foreach(generate_series(1, 6), raster_value('slab2_depth', @element, $geometry))"
SLABS = "array('Sumatra-Java', 'Sulawesi', 'Halmahera', 'Philippines', 'Cotabato', 'New Guinea')"
WHICH = ("with_variable('gaps', array_foreach(" + BANDS + ", abs(\"depth\" + @element)),\n"
         "with_variable('least', array_min(array_filter(@gaps, @element IS NOT NULL)),\n"
         "  CASE WHEN @least IS NOT NULL THEN " + SLABS + "[array_find(@gaps, @least)] END))")
SLAB_COLOURS = {"Sumatra-Java": "#d7301f", "Sulawesi": "#2c7fb8", "Halmahera": "#41ab5d", "Philippines": "#feb24c",
                "Cotabato": "#8c510a", "New Guinea": "#7a0177"}
MAIN_COLOURS = {"us2000ggbs": "#2c7fb8", "us1000g3ub": "#d7301f", "us1000gcvr": "#41ab5d", "us1000gda5": "#7a0177"}
BOX = QgsRectangle(115.55, -8.95, 117.15, -7.95)
TITLE_69 = "M 6.9 - 36 km NW of Labuan Lombok"


def more_layers():
    s.lb = QgsVectorLayer(str(DATA / "lombok_2018.geojson"), "lombok_2018", "ogr")
    QgsProject.instance().addMapLayer(s.lb)
    s.lb.setDisplayExpression('"title"')
    s.slab = QgsRasterLayer(str(DATA / "slab2_depth.tif"), "slab2_depth")
    QgsProject.instance().addMapLayer(s.slab)
    QgsProject.instance().layerTreeRoot().findLayer(s.slab.id()).setItemVisibilityChecked(False)
    notes.append(f"lombok_2018: {s.lb.featureCount()} features")


def calculator(name, layer, expression, place=None):
    def step():
        target = layer() if callable(layer) else layer or s.eq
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
                notes.append(f"{name}: picker on '{f['title'] if f.isValid() else None}'")
            wait(40)
            labels = [w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 300]
            notes.append(f"{name}: expression {expression!r}; labels: " + " | ".join(labels))
        s.snap_dialog(name, lambda: iface.actionOpenFieldCalculator().trigger(), look)
    step.__name__ = "calc_" + name.replace("-", "_")
    return step


def main_field():
    s.lb.addExpressionField(MAIN, QgsField("main", QMetaType.Type.QString))
    categories = [QgsRendererCategory(v, QgsMarkerSymbol.createSimple({"name": "circle", "color": c, "size": "2.4", "outline_color": "#ffffff", "outline_width": "0.2"}), v)
                  for v, c in MAIN_COLOURS.items()]
    categories.append(QgsRendererCategory(None, QgsMarkerSymbol.createSimple({"name": "circle", "color": "#9a9a9a", "size": "2.4", "outline_color": "#ffffff", "outline_width": "0.2"}), ""))
    s.lb.setRenderer(Cat("main", categories))
    node = QgsProject.instance().layerTreeRoot().findLayer(s.lb.id())
    node.setCustomProperty("showFeatureCount", True)
    node.setExpanded(True)
    QgsProject.instance().layerTreeRoot().findLayer(s.eq.id()).setItemVisibilityChecked(False)
    s.lb.countSymbolFeatures()
    settle(BOX)
    for _ in range(40):
        wait(5)
    iface.layerTreeView().refreshLayerSymbology(s.lb.id())
    settle(BOX)
    model = iface.layerTreeView().layerTreeModel()
    index = model.node2index(node)
    notes.append("main legend: " + " | ".join(str(model.index(r, 0, index).data()) for r in range(model.rowCount(index))))
    s.snap("11-sequence")


def relation():
    s.ms = QgsVectorLayer(str(DATA / "lombok_2018.geojson"), "main shocks", "ogr")
    s.ms.setSubsetString('"mag" >= 6')
    s.ms.setDisplayExpression('"title"')
    QgsProject.instance().addMapLayer(s.ms)
    QgsProject.instance().layerTreeRoot().findLayer(s.ms.id()).setItemVisibilityChecked(False)
    rel = QgsRelation()
    rel.setReferencingLayer(s.lb.id())
    rel.setReferencedLayer(s.ms.id())
    rel.addFieldPair("main", "id")
    rel.setId("main_shock")
    rel.setName("aftershocks")
    QgsProject.instance().relationManager().addRelation(rel)
    notes.append(f"relation valid {rel.isValid()}; main shocks {s.ms.featureCount()}")

    def look(dialog):
        dialog.resize(1000, 560)
        for lw in dialog.findChildren(QListWidget):
            for i in range(lw.count()):
                if lw.item(i).text() == "Relations":
                    lw.setCurrentRow(i)
        wait(30)
        labels = [w.text() for w in dialog.findChildren(QAbstractButton) if w.isVisible() and w.text()]
        notes.append("relations page buttons: " + " | ".join(labels))
        heads = []
        for tv in dialog.findChildren(QWidget):
            if tv.isVisible() and tv.metaObject().className() in ("QTreeWidget", "QTableView", "QTreeView", "QgsRelationManagerTreeView"):
                m = getattr(tv, "model", lambda: None)()
                if m is not None and m.columnCount() > 2:
                    heads.append(tv.metaObject().className() + ": " + " / ".join(str(m.headerData(c, Qt.Orientation.Horizontal)) for c in range(m.columnCount())))
                    heads.append("  rows: " + " || ".join(" / ".join(str(m.index(r, c).data()) for c in range(m.columnCount())) for r in range(m.rowCount())))
        notes.append("relations page: " + " ;; ".join(heads))
    s.snap_dialog("11-relations", lambda: iface.showProjectPropertiesDialog(), look)


def form():
    f = next(s.ms.getFeatures(QgsFeatureRequest().setFilterExpression("\"id\" = 'us1000g3ub'")))
    context = QgsAttributeEditorContext()
    context.setVectorLayerTools(iface.vectorLayerTools())
    t = time.time()
    dialog = QgsAttributeDialog(s.ms, f, False, iface.mainWindow(), True, context)
    dialog.resize(900, 760)
    dialog.show()
    for _ in range(30):
        wait(3)
    labels = [w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 120]
    notes.append(f"form after {time.time() - t:.0f} s; labels: " + " | ".join(labels[:60]))
    for w in dialog.findChildren(QWidget):
        if w.isVisible() and w.metaObject().className() in ("QgsRelationEditorWidget", "QgsCollapsibleGroupBox", "QgsDualView"):
            notes.append(f"  {w.metaObject().className()} '{getattr(w, 'title', lambda: '')()}' at {w.mapTo(dialog, QPoint(0, 0)).y()}")
    from qgis.PyQt.QtWidgets import QScrollArea
    for area in dialog.findChildren(QScrollArea):
        bar = area.verticalScrollBar()
        bar.setValue(bar.maximum())
    wait(20)
    views = [sip.cast(v, QgsDualView) for v in find(dialog, "QgsDualView")]
    for v in views:
        notes.append(f"  dual view rows: {v.masterModel().rowCount()}")
    dialog.grab().save(str(s.OUT / "11-form.png"))
    dialog.close()


def main_table():
    s.ms.addExpressionField("relation_aggregate('main_shock', 'count', \"id\")", QgsField("aftershocks", QMetaType.Type.Int))
    s.ms.addExpressionField("array_to_string(array_foreach(array_slice(array_sort(relation_aggregate('main_shock', 'array_agg', \"mag\"), ascending:=false), 0, 4), format_number(@element, 1)), ', ')",
                            QgsField("largest", QMetaType.Type.QString))
    s.ms.addExpressionField("array_length(array_filter(relation_aggregate('main_shock', 'array_agg', \"time\"), @element - \"time\" < 86400000))",
                            QgsField("first_day", QMetaType.Type.Int))
    config = s.ms.attributeTableConfig()
    keep = {"mag", "title", "aftershocks", "largest", "first_day"}
    cols = config.columns()
    widths = {"mag": 40, "title": 250, "aftershocks": 80, "largest": 165, "first_day": 70}
    for c in cols:
        c.hidden = c.name not in keep
        if c.name in widths:
            c.width = widths[c.name]
    config.setColumns(cols)
    s.ms.setAttributeTableConfig(config)
    t = time.time()
    dialog = iface.showAttributeTable(s.ms)
    dialog.resize(1000, 260)
    view = sip.cast(find(dialog, "QgsDualView")[0], QgsDualView)
    for _ in range(60):
        wait(3)
    model = view.masterModel()
    rows = [" / ".join(str(model.index(r, c).data()) for c in range(model.columnCount()) if str(model.headerData(c, Qt.Orientation.Horizontal)) in keep)
            for r in range(model.rowCount())]
    notes.append(f"main shocks table after {time.time() - t:.0f} s: " + " || ".join(rows))
    dialog.grab().save(str(s.OUT / "11-main-table.png"))
    dialog.close()


def slab_map():
    layer = s.eq.clone()
    layer.setName("nearest slab")
    categories = [QgsRendererCategory(v, QgsMarkerSymbol.createSimple({"name": "circle", "color": c, "size": "1.2", "outline_style": "no"}), v)
                  for v, c in SLAB_COLOURS.items()]
    layer.setRenderer(Cat(WHICH, categories))
    layer.setLabelsEnabled(False)
    QgsProject.instance().addMapLayer(layer, False)
    QgsProject.instance().layerTreeRoot().insertLayer(0, layer)
    node = QgsProject.instance().layerTreeRoot().findLayer(layer.id())
    node.setCustomProperty("showFeatureCount", True)
    node.setExpanded(True)
    for lyr in (s.eq, s.lb, s.ms):
        QgsProject.instance().layerTreeRoot().findLayer(lyr.id()).setItemVisibilityChecked(False)
    QgsProject.instance().layerTreeRoot().findLayer(s.lb.id()).setExpanded(False)
    layer.countSymbolFeatures()
    settle(s.eq.extent())
    for _ in range(80):
        wait(5)
    iface.layerTreeView().refreshLayerSymbology(layer.id())
    settle(s.eq.extent())
    model = iface.layerTreeView().layerTreeModel()
    index = model.node2index(node)
    notes.append("slab legend: " + " | ".join(str(model.index(r, 0, index).data()) for r in range(model.rowCount(index))))
    s.snap("11-slabs")


def write_notes():
    (s.OUT / "ch11-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


s.run("ch11", [s.light, setup, setup_style, more_layers,
               calculator("11-types", lambda: s.lb, TYPES, TITLE_69),
               calculator("11-main-array", lambda: s.lb, MAIN_ARRAY, TITLE_69),
               write_notes, main_field, write_notes, relation, write_notes, form, write_notes,
               main_table, write_notes, slab_map, write_notes])
