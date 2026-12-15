"""Screenshots of Chapter 13: the New GeoPackage Layer dialog for the layer of felt reports, a default value and a
constraint on the Attributes Form page, the form of a new report filled by its defaults, a map tip in HTML on an
earthquake of Lombok, and an action that opens its USGS event page.
Run with: python qgis/shoot.py ch13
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
from qgis.core import (Qgis, QgsAction, QgsAttributeTableConfig, QgsCoordinateReferenceSystem, QgsDefaultValue,  # noqa: E402
                       QgsExpressionContext, QgsExpressionContextUtils, QgsFieldConstraints, QgsFields, QgsGeometry,
                       QgsPointXY, QgsVectorFileWriter, QgsVectorLayerUtils, QgsWkbTypes)
from qgis.gui import QgsAttributeDialog, QgsAttributeEditorContext, QgsMapTip  # noqa: E402
from qgis.PyQt.QtCore import Qt  # noqa: E402
from qgis.PyQt.QtWidgets import QLineEdit, QTreeWidget, QTreeView, QPushButton, QToolButton  # noqa: E402

UTM = "'EPSG:' || (if($y < 0, 32700, 32600) + floor(($x + 180) / 6) + 1)"
QUAKE = "overlay_nearest('lombok_2018', \"title\", filter:=\"mag\" >= 6)[0]"
KM = ("with_variable('utm', " + UTM + ",\n"
      "  length(transform(shortest_line($geometry, overlay_nearest('lombok_2018', $geometry, filter:=\"mag\" >= 6)[0]),\n"
      "                   'EPSG:4326', @utm)) / 1000)")
DEFAULTS = {"reported": "now()", "province": "array_first(overlay_within('provinces', \"wadmpr\"))", "quake": QUAKE,
            "km": "round(" + KM + ", 1)"}
CONSTRAINTS = {"reported": ('"reported" <= now()', "A report cannot come from the future"),
               "shaking": ("\"shaking\" IN ('weak', 'strong', 'damage')", "weak, strong or damage"),
               "province": ('"province" IS NOT NULL', "Reports must be on land, in a province")}
MAPTIP = ("<b>[% \"title\" %]</b><br>\n"
          "[% format_date(convert_timezone(datetime_from_epoch(\"time\"), timezone_from_id('Asia/Makassar')), 'd MMMM yyyy HH:mm t', 'id') %]<br>\n"
          "Depth [% format_number(z($geometry), 0) %] km, [% coalesce(\"felt\", 0) %] Did You Feel It? reports")
LOMBOK_PT = (116.10, -8.58)
BOX = QgsRectangle(115.55, -8.95, 117.15, -7.95)
FIELDS = (("reported", "Date"), ("shaking", "Text"), ("province", "Text"), ("quake", "Text"), ("km", "Decimal"))


def labels_of(dialog, limit=120):
    return [w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < limit]


def more_layers():
    s.lb = QgsVectorLayer(str(DATA / "lombok_2018.geojson"), "lombok_2018", "ogr")
    QgsProject.instance().addMapLayer(s.lb)
    s.lb.setDisplayExpression('"title"')
    s.lb.renderer().symbol().setColor(QColor("#d7301f"))
    s.lb.renderer().symbol().setSize(2.4)
    QgsProject.instance().layerTreeRoot().findLayer(s.eq.id()).setItemVisibilityChecked(False)
    settle(BOX)


def new_layer_dialog():
    def look(dialog):
        dialog.resize(640, 760)
        boxes = [w for w in dialog.findChildren(QLineEdit) if w.isVisible()]
        names = {w.objectName(): w for w in dialog.findChildren(QWidget)}
        notes.append("new gpkg widgets: " + ", ".join(sorted(n for n in names if n.startswith("m"))[:80]))
        if "mTableNameEdit" in names:
            names["mTableNameEdit"].setText("reports")
        if "mDatabase" in names:
            try:
                names["mDatabase"].setFilePath(str(DATA / "reports.gpkg"))
            except Exception as e:
                notes.append(f"database path: {e}")
        geom = names.get("mGeometryTypeBox")
        if geom is not None:
            geom = sip.cast(geom, QComboBox)
            notes.append("geometry types: " + " | ".join(geom.itemText(i) for i in range(geom.count())))
            geom.setCurrentIndex(geom.findText("Point"))
        ftype = names.get("mFieldTypeBox")
        if ftype is not None:
            ftype = sip.cast(ftype, QComboBox)
            types = [ftype.itemText(i) for i in range(ftype.count())]
            notes.append("field types: " + " | ".join(types))
            for fname, kind in FIELDS:
                sip.cast(names["mFieldNameEdit"], QLineEdit).setText(fname)
                want = [t for t in types if (kind == "Date" and "Date" in t and "Time" in t) or (kind != "Date" and t.startswith(kind))]
                if want:
                    ftype.setCurrentIndex(types.index(want[0]))
                sip.cast(names["mAddAttributeButton"], QAbstractButton).click()
                wait(3)
        wait(10)
        notes.append("new gpkg labels: " + " | ".join(labels_of(dialog)))
        notes.append("new gpkg buttons: " + " | ".join(w.text() for w in dialog.findChildren(QAbstractButton) if w.isVisible() and w.text()))
        for tree in dialog.findChildren(QTreeWidget):
            if tree.isVisible():
                notes.append("fields list: " + " || ".join(" / ".join(tree.topLevelItem(i).text(c) for c in range(tree.columnCount()))
                                                           for i in range(tree.topLevelItemCount())))
    from qgis.PyQt.QtGui import QAction
    act = iface.mainWindow().findChild(QAction, "mActionNewGeoPackageLayer")
    notes.append(f"new gpkg action: {act.text() if act else None}")
    s.snap_dialog("13-new-layer", lambda: act.trigger(), look)


def make_reports():
    fields = QgsFields()
    for name, kind in (("reported", QMetaType.Type.QDateTime), ("shaking", QMetaType.Type.QString),
                       ("province", QMetaType.Type.QString), ("quake", QMetaType.Type.QString), ("km", QMetaType.Type.Double)):
        fields.append(QgsField(name, kind))
    options = QgsVectorFileWriter.SaveVectorOptions()
    options.layerName = "reports"
    options.driverName = "GPKG"
    writer = QgsVectorFileWriter.create(str(DATA / "reports.gpkg"), fields, QgsWkbTypes.Type.Point,
                                        QgsCoordinateReferenceSystem("EPSG:4326"), QgsProject.instance().transformContext(), options)
    del writer
    s.rep = QgsVectorLayer(f"{DATA / 'reports.gpkg'}|layername=reports", "reports", "ogr")
    QgsProject.instance().addMapLayer(s.rep)
    for name, text in DEFAULTS.items():
        s.rep.setDefaultValueDefinition(s.rep.fields().indexOf(name), QgsDefaultValue(text))
    for name, (text, desc) in CONSTRAINTS.items():
        s.rep.setConstraintExpression(s.rep.fields().indexOf(name), text, desc)
    s.rep.setFieldConstraint(s.rep.fields().indexOf("shaking"), QgsFieldConstraints.Constraint.ConstraintNotNull)
    sym = s.rep.renderer().symbol()
    sym.setColor(QColor("#2c7fb8"))
    sym.setSize(3)
    notes.append(f"reports: valid {s.rep.isValid()}, fields {s.rep.fields().names()}")


def form_page():
    def look(dialog):
        dialog.resize(1100, 760)
        for lw in dialog.findChildren(QListWidget):
            for i in range(lw.count()):
                if lw.item(i).text() == "Attributes Form":
                    lw.setCurrentRow(i)
        wait(30)
        picked = False
        for tree in dialog.findChildren(QTreeView):
            if not tree.isVisible():
                continue
            m = tree.model()

            def walk(parent, depth=0):
                for r in range(m.rowCount(parent)):
                    idx = m.index(r, 0, parent)
                    yield idx
                    yield from walk(idx, depth + 1)
            for idx in walk(tree.rootIndex()):
                if str(idx.data()) == "province":
                    tree.setCurrentIndex(idx)
                    tree.scrollTo(idx)
                    picked = True
                    break
            if picked:
                break
        wait(30)
        notes.append(f"attributes form page: province picked {picked}; labels: " + " | ".join(labels_of(dialog)))
        notes.append("attributes form checkboxes: " + " | ".join(f"{w.text()}={w.isChecked()}" for w in dialog.findChildren(QAbstractButton)
                                                                 if w.isVisible() and w.text() and w.isCheckable()))
        edits = [f"{w.objectName()}='{w.text()[:80]}'" for w in dialog.findChildren(QLineEdit) if w.isVisible() and w.text()]
        notes.append("attributes form edits: " + " | ".join(edits))
    s.snap_dialog("13-form-page", lambda: iface.showLayerProperties(s.rep, "mOptsPage_AttributesForm"), look)


def new_report():
    s.rep.startEditing()
    iface.setActiveLayer(s.rep)
    ctx = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(s.rep))
    f = QgsVectorLayerUtils.createFeature(s.rep, QgsGeometry.fromPointXY(QgsPointXY(*LOMBOK_PT)), {}, ctx)
    context = QgsAttributeEditorContext()
    context.setVectorLayerTools(iface.vectorLayerTools())
    dialog = QgsAttributeDialog(s.rep, f, False, iface.mainWindow(), True, context)
    dialog.setMode(QgsAttributeEditorContext.Mode.AddFeatureMode)
    dialog.resize(560, 330)
    dialog.show()
    for _ in range(20):
        wait(3)
    notes.append("new report form labels: " + " | ".join(labels_of(dialog, 300)))
    notes.append("new report form edits: " + " | ".join(f"'{w.text()[:60]}'" for w in dialog.findChildren(QLineEdit) if w.isVisible()))
    tips = sorted({w.toolTip()[:200] for w in dialog.findChildren(QWidget) if w.isVisible() and w.toolTip()})
    notes.append("new report form tooltips: " + " || ".join(tips))
    ok = [b for b in dialog.findChildren(QPushButton) if b.text() == "OK"]
    notes.append(f"OK enabled: {[b.isEnabled() for b in ok]}")
    dialog.grab().save(str(s.OUT / "13-new-report.png"))
    dialog.close()
    f["shaking"] = "strong"
    notes.append(f"add with shaking strong: {s.rep.addFeature(f)}, commit {s.rep.commitChanges()}, count {s.rep.featureCount()}")
    s.rep.triggerRepaint()


def map_tip():
    s.lb.setMapTipTemplate(MAPTIP)
    settle(BOX)
    canvas = iface.mapCanvas()
    f = next(s.lb.getFeatures(QgsFeatureRequest().setFilterExpression("\"id\" = 'us1000g3ub'")))
    point = f.geometry().asPoint()
    pixel = canvas.getCoordinateTransform().transform(point)
    s.tip = QgsMapTip()
    from qgis.core import QgsPointXY as P
    from qgis.PyQt.QtCore import QPoint as QP
    s.tip.showMapTip(s.lb, P(point), QP(int(pixel.x()), int(pixel.y())), canvas)
    for _ in range(40):
        wait(3)
    shown = [w for w in canvas.findChildren(QWidget) if w.isVisible() and w.metaObject().className() in ("QgsWebView", "QTextBrowser", "QWebView", "QgsMapTipWidget")]
    notes.append(f"map tip widgets: {[w.metaObject().className() for w in shown]}; pixel {pixel.x():.0f},{pixel.y():.0f}")
    s.snap("13-maptip")


def action():
    a = QgsAction(Qgis.AttributeActionType.OpenUrl, "USGS event page", '[% "url" %]', "", False, "", {"Feature", "Canvas"})
    s.lb.actions().addAction(a)
    config = s.lb.attributeTableConfig()
    config.setActionWidgetVisible(True)
    config.setActionWidgetStyle(QgsAttributeTableConfig.ActionWidgetStyle.ButtonList)
    cols = config.columns()
    keep = {"title", "mag", "felt"}
    for c in cols:
        if c.type == c.type.Field:
            c.hidden = c.name not in keep
            if c.name == "title":
                c.width = 300
    config.setColumns(cols)
    s.lb.setAttributeTableConfig(config)
    dialog = iface.showAttributeTable(s.lb, '"mag" >= 6')
    for _ in range(30):
        wait(3)
    notes.append("actions table buttons: " + " | ".join(sorted({w.text() for w in dialog.findChildren(QAbstractButton) if w.isVisible() and w.text()})))
    dialog.grab().save(str(s.OUT / "13-action.png"))
    dialog.close()

    def look(dialog):
        dialog.resize(1000, 600)
        for lw in dialog.findChildren(QListWidget):
            for i in range(lw.count()):
                if lw.item(i).text() == "Actions":
                    lw.setCurrentRow(i)
        wait(30)
        notes.append("actions page labels: " + " | ".join(labels_of(dialog)) + " || buttons: " +
                     " | ".join(w.text() for w in dialog.findChildren(QAbstractButton) if w.isVisible() and w.text()))
        def grab_nested():
            inner = QApplication.activeModalWidget()
            if inner is not None and inner is not dialog:
                inner.resize(620, 560)
                wait(5)
                notes.append("add action dialog labels: " + " | ".join(labels_of(inner)) + " || checkboxes: " +
                             " | ".join(f"{w.text()}={w.isChecked()}" for w in inner.findChildren(QAbstractButton) if w.isVisible() and w.text() and w.isCheckable()))
                combos = [sip.cast(w, QComboBox) for w in inner.findChildren(QComboBox) if w.isVisible()]
                notes.append("add action combos: " + " || ".join(" | ".join(c.itemText(i) for i in range(c.count())) for c in combos))
                inner.grab().save(str(s.OUT / "13-add-action.png"))
                inner.reject()
        add = [w for w in dialog.findChildren(QAbstractButton) if w.isVisible() and w.objectName() in ("mAddButton", "mAddAction")]
        notes.append(f"add buttons: {[w.objectName() for w in add]}")
        if add:
            QTimer.singleShot(2500, grab_nested)
            add[0].click()
            wait(10)
        for tv in dialog.findChildren(QWidget):
            if tv.isVisible() and tv.metaObject().className() == "QTableWidget":
                t = tv
                notes.append("actions table: " + " / ".join(t.horizontalHeaderItem(c).text() for c in range(t.columnCount())) + " :: " +
                             " || ".join(" / ".join((t.item(r, c).text() if t.item(r, c) else "") for c in range(t.columnCount())) for r in range(t.rowCount())))
    s.snap_dialog("13-actions-page", lambda: iface.showLayerProperties(s.lb, "mOptsPage_Actions"), look)


def ui_names():
    from qgis.PyQt.QtGui import QAction
    names = ("mActionToggleEditing", "mActionAddFeature", "mActionSaveLayerEdits", "mActionMapTips", "mActionShowMapTips",
             "mActionNewGeoPackageLayer", "mActionIdentify")
    found = []
    for n in names:
        a = iface.mainWindow().findChild(QAction, n)
        found.append(f"{n}={a.text() if a else None}")
    notes.append("actions: " + " | ".join(found))
    for menu in iface.mainWindow().menuBar().actions():
        if menu.text().replace("&", "") == "View" and menu.menu():
            notes.append("View menu: " + " | ".join(x.text().replace("&", "") for x in menu.menu().actions() if x.text()))

    def look(dialog):
        dialog.resize(1000, 600)
        for lw in dialog.findChildren(QListWidget):
            for i in range(lw.count()):
                if lw.item(i).text() == "Display":
                    lw.setCurrentRow(i)
        wait(30)
        notes.append("display page labels: " + " | ".join(labels_of(dialog)) + " || buttons: " +
                     " | ".join(w.text() for w in dialog.findChildren(QAbstractButton) if w.isVisible() and w.text()))
    s.snap_dialog("13-display-page", lambda: iface.showLayerProperties(s.lb, "mOptsPage_Display"), look)


def write_notes():
    (s.OUT / "ch13-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


s.run("ch13", [s.light, setup, setup_style, more_layers, new_layer_dialog, write_notes, make_reports, form_page, write_notes,
               new_report, write_notes, map_tip, write_notes, action, write_notes, ui_names, write_notes])
