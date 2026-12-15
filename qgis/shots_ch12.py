"""Screenshots of Chapter 12: project variables in Project Properties, a layer variable that overrides one, the labels
of Chapter 7 driven by a variable and by the map scale, the provinces coloured by their time zone from a map in a
project variable, and the local time of an earthquake in the expression preview.
Run with: python qgis/shoot.py ch12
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
from qgis.core import QgsExpressionContextUtils, QgsCategorizedSymbolRenderer as Cat, QgsFillSymbol  # noqa: E402
from qgis.gui import QgsCodeEditorExpression, QgsFeaturePickerWidget  # noqa: E402
from qgis.PyQt.QtCore import Qt  # noqa: E402
from qgis.PyQt.QtTest import QTest  # noqa: E402

HTML1 = "'<b>M' || format_number(\"mag\", 1) || '</b>  ' || format_date(\"time\", 'd MMM yyyy')"
PLACE = "'<br><span style=\"font-weight:normal\">' || replace(wordwrap(\"place\", 22), '\\n', '<br>') || '</span>'"
LABEL = "CASE WHEN \"mag\" >= @strong OR (\"mag\" >= 6 AND @map_scale < 3000000) THEN " + HTML1 + " || " + PLACE + " END"
SIZE = 'scale_linear("mag", 7, 9.1, 8, 14)'
PRIORITY = 'scale_linear("mag", 7, 9.1, 5, 10)'
ZONES = ('{"1": "Asia/Jakarta", "2": "Asia/Jakarta", "3": "Asia/Jakarta", "5": "Asia/Makassar", '
         '"61": "Asia/Pontianak", "62": "Asia/Pontianak", "63": "Asia/Makassar", "64": "Asia/Makassar", '
         '"65": "Asia/Makassar", "7": "Asia/Makassar", "8": "Asia/Jayapura", "9": "Asia/Jayapura"}')
ZONE = ("with_variable('zones', json_to_map(@province_zones),\n"
        "  coalesce(map_get(@zones, left(\"kdppum\", 2)), map_get(@zones, left(\"kdppum\", 1))))")
LOCAL = ("with_variable('zone', array_first(overlay_within('provinces', \"zone\", cache:=true)),\n"
         "  format_date(convert_timezone(\"time\", timezone_from_id(@zone)), 'd MMMM yyyy HH:mm t', 'id'))")
ZONE_COLOURS = {"Asia/Jakarta": "#9ecae1", "Asia/Pontianak": "#c6dbef", "Asia/Makassar": "#fdd0a2", "Asia/Jayapura": "#c7e9c0"}
WHOLE = QgsRectangle(90.5, -14.5, 144.5, 9.5)
BOX = QgsRectangle(115.55, -8.95, 117.15, -7.95)
notes = []


def label(expression, html=False, size=None, priority=None, overlap=None, wrap=None):
    settings = QgsPalLayerSettings()
    settings.fieldName = expression
    settings.isExpression = True
    fmt = QgsTextFormat()
    fmt.setFont(QFont("Arial"))
    fmt.setSize(8)
    fmt.setAllowHtmlFormatting(html)
    buffer = QgsTextBufferSettings()
    buffer.setEnabled(True)
    buffer.setSize(0.8)
    buffer.setColor(QColor("white"))
    fmt.setBuffer(buffer)
    settings.setFormat(fmt)
    props = settings.dataDefinedProperties()
    if size:
        props.setProperty(QgsPalLayerSettings.Property.Size, QgsProperty.fromExpression(size))
    if priority:
        props.setProperty(QgsPalLayerSettings.Property.Priority, QgsProperty.fromExpression(priority))
    settings.setDataDefinedProperties(props)
    if overlap is not None:
        settings.placementSettings().setOverlapHandling(overlap)
    if wrap:
        settings.autoWrapLength = wrap
    s.eq.setLabeling(QgsVectorLayerSimpleLabeling(settings))
    s.eq.setLabelsEnabled(True)
    s.eq.triggerRepaint()


def placed(name):
    canvas = iface.mapCanvas()
    canvas.refresh()
    canvas.waitWhileRendering()
    wait(20)
    results = canvas.labelingResults()
    labels = [l for l in results.allLabels() if l.layerID == s.eq.id()] if results else []
    ids = {l.featureId for l in labels}
    texts = sorted({l.labelText.split("<br>")[0] for l in labels})[:12]
    notes.append(f"{name}: {len(ids)} features labelled ({canvas.width()} x {canvas.height()} px, scale 1:{canvas.scale():,.0f}); {texts}")
    return ids


def variables():
    QgsExpressionContextUtils.setProjectVariable(QgsProject.instance(), "strong", "7")
    QgsExpressionContextUtils.setProjectVariable(QgsProject.instance(), "rule", '"mag" >= @strong AND "depth" > 300')
    QgsExpressionContextUtils.setProjectVariable(QgsProject.instance(), "province_zones", ZONES)

    def look(dialog):
        dialog.resize(1000, 600)
        for lw in dialog.findChildren(QListWidget):
            for i in range(lw.count()):
                if lw.item(i).text() == "Variables":
                    lw.setCurrentRow(i)
        wait(30)
        rows = []
        for tv in dialog.findChildren(QWidget):
            if tv.isVisible() and tv.metaObject().className() == "QgsVariableEditorTree":
                m = tv.model()
                for r in range(m.rowCount()):
                    top = m.index(r, 0)
                    kids = [f"{m.index(k, 0, top).data()}={str(m.index(k, 1, top).data())[:30]}" for k in range(m.rowCount(top))
                            if not str(m.index(k, 0, top).data()).startswith(("user_", "project_author"))]
                    rows.append(f"{top.data()}: " + ", ".join(kids))
        notes.append("project variables page: " + " || ".join(rows)[:400])
        for tv in dialog.findChildren(QWidget):
            if tv.isVisible() and tv.metaObject().className() == "QgsVariableEditorTree":
                tv.collapseAll()
                m = tv.model()
                for r in range(m.rowCount()):
                    if str(m.index(r, 0).data()) == "Project":
                        tv.expand(m.index(r, 0))
                bar = tv.verticalScrollBar()
                bar.setValue(bar.maximum())
        wait(20)
    s.snap_dialog("12-project-variables", lambda: iface.showProjectPropertiesDialog(), look)


def strong_labels():
    label(LABEL, html=True, size=SIZE, priority=PRIORITY)
    s.eq.setLabelsEnabled(True)
    iface.mapCanvas().setExtent(WHOLE)
    wait(10)
    placed("whole, strong 7")
    s.snap("12-whole")
    QgsExpressionContextUtils.setProjectVariable(QgsProject.instance(), "strong", "8")
    s.eq.triggerRepaint()
    placed("whole, strong 8")
    s.snap("12-whole-8")
    QgsExpressionContextUtils.setProjectVariable(QgsProject.instance(), "strong", "7")
    s.eq.triggerRepaint()


def layer_variable():
    QgsExpressionContextUtils.setLayerVariable(s.eq, "strong", "8")
    s.eq.triggerRepaint()
    placed("whole, layer strong 8, project 7")

    def look(dialog):
        dialog.resize(1000, 600)
        for lw in dialog.findChildren(QListWidget):
            for i in range(lw.count()):
                if lw.item(i).text() == "Variables":
                    lw.setCurrentRow(i)
        wait(30)
        rows = []
        for tv in dialog.findChildren(QWidget):
            if tv.isVisible() and tv.metaObject().className() == "QgsVariableEditorTree":
                m = tv.model()
                for r in range(m.rowCount()):
                    top = m.index(r, 0)
                    kids = [f"{m.index(k, 0, top).data()}={str(m.index(k, 1, top).data())[:30]}" for k in range(m.rowCount(top))
                            if str(m.index(k, 0, top).data()) in ("strong", "rule", "layer_name", "province_zones")]
                    rows.append(f"{top.data()}: " + ", ".join(kids))
        notes.append("layer variables page: " + " || ".join(rows))
    s.snap_dialog("12-layer-variables", lambda: iface.showLayerProperties(s.eq, "mOptsPage_Variables"), look)
    QgsExpressionContextUtils.setLayerVariables(s.eq, {})
    s.eq.triggerRepaint()


def zoomed():
    iface.mapCanvas().setExtent(BOX)
    wait(10)
    placed("Lombok, strong 7")
    s.snap("12-lombok")


def zones():
    s.prov.addExpressionField(ZONE, QgsField("zone", QMetaType.Type.QString))
    categories = [QgsRendererCategory(v, QgsFillSymbol.createSimple({"color": c, "outline_color": "#7a7a7a", "outline_width": "0.2"}), v)
                  for v, c in ZONE_COLOURS.items()]
    s.prov.setRenderer(Cat("zone", categories))
    node = QgsProject.instance().layerTreeRoot().findLayer(s.prov.id())
    node.setCustomProperty("showFeatureCount", True)
    node.setExpanded(True)
    QgsProject.instance().layerTreeRoot().findLayer(s.eq.id()).setItemVisibilityChecked(False)
    s.prov.countSymbolFeatures()
    settle(WHOLE)
    for _ in range(20):
        wait(5)
    iface.layerTreeView().refreshLayerSymbology(s.prov.id())
    settle(WHOLE)
    model = iface.layerTreeView().layerTreeModel()
    index = model.node2index(node)
    notes.append("zone legend: " + " | ".join(str(model.index(r, 0, index).data()) for r in range(model.rowCount(index))))
    s.snap("12-zones")
    QgsProject.instance().layerTreeRoot().findLayer(s.eq.id()).setItemVisibilityChecked(True)


def calculator(name, expression, place):
    def step():
        iface.setActiveLayer(s.eq)

        def look(dialog):
            dialog.resize(1000, 680)
            editor = sip.cast(find(dialog, "QgsCodeEditorExpression")[0], QgsCodeEditorExpression)
            editor.setText(expression)
            picker = sip.cast(find(dialog, "QgsFeaturePickerWidget")[0], QgsFeaturePickerWidget)
            wait(30)
            combo = picker.findChild(QComboBox)
            combo.setFocus()
            combo.lineEdit().selectAll()
            QTest.keyClicks(combo.lineEdit(), place)
            wait(40)
            QTest.keyClick(combo.lineEdit(), Qt.Key.Key_Return)
            wait(60)
            f = picker.feature()
            notes.append(f"{name}: picker on '{f['place'] if f.isValid() else None}'")
            labels = [w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 200]
            notes.append(f"{name}: labels: " + " | ".join(labels))
            for tree in find(dialog, "QgsExpressionTreeView"):
                m = tree.model()
                groups = [str(m.index(r, 0).data()) for r in range(m.rowCount())]
                notes.append(f"{name}: function list groups: " + " | ".join(groups))
                for r in range(m.rowCount()):
                    if str(m.index(r, 0).data()) == "Variables":
                        top = m.index(r, 0)
                        notes.append(f"{name}: Variables group: " + " | ".join(str(m.index(k, 0, top).data()) for k in range(m.rowCount(top))))
        s.snap_dialog(name, lambda: iface.actionOpenFieldCalculator().trigger(), look)
    step.__name__ = "calc_" + name.replace("-", "_")
    return step


def write_notes():
    (s.OUT / "ch12-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


s.run("ch12", [s.light, setup, setup_style, variables, write_notes, strong_labels, write_notes, layer_variable, write_notes,
               zoomed, write_notes, zones, write_notes,
               calculator("12-local", LOCAL, "36 km NW of Labuan Lombok"),
               calculator("12-local-pundong", LOCAL, "10 km E of Pundong"), write_notes])
