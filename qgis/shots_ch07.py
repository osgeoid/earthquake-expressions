"""Screenshots of Chapter 7: the Labels page, every place labelled, the strong earthquakes labelled on two lines,
HTML labels, and labels sized and ranked by magnitude; counts of the labels QGIS places.
Run with: python qgis/shoot.py ch07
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

LINE1 = "'M' || format_number(\"mag\", 1) || '  ' || format_date(\"time\", 'd MMM yyyy')"
HTML1 = "'<b>M' || format_number(\"mag\", 1) || '</b>  ' || format_date(\"time\", 'd MMM yyyy')"
LABELS = {
    "place": '"place"',
    "case": "CASE WHEN \"mag\" >= 7 THEN " + LINE1 + " || '\\n' || \"place\" END",
    "wrapped": "CASE WHEN \"mag\" >= 7 THEN " + LINE1 + " || '\\n' || wordwrap(\"place\", 22) END",
    "html newline": "CASE WHEN \"mag\" >= 7 THEN " + HTML1 + " || '\\n' || wordwrap(\"place\", 22) END",
    "html bold": "CASE WHEN \"mag\" >= 7 THEN " + HTML1 + " || '<br>' || replace(wordwrap(\"place\", 22), '\\n', '<br>') END",
    "html": "CASE WHEN \"mag\" >= 7 THEN " + HTML1 + " || '<br><span style=\"font-weight:normal\">' || replace(wordwrap(\"place\", 22), '\\n', '<br>') || '</span>' END",
}
SIZE = 'scale_linear("mag", 7, 9.1, 8, 14)'
PRIORITY = 'scale_linear("mag", 7, 9.1, 5, 10)'
SUMATRA = QgsRectangle(91.5, -3.5, 104.5, 7.0)
WHOLE = QgsRectangle(90.5, -14.5, 144.5, 9.5)
ACEH = QgsRectangle(93.0, 1.0, 98.0, 4.6)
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
    notes.append(f"{name}: {len(ids)} features labelled on the canvas ({canvas.width()} x {canvas.height()} px, "
                 f"scale 1:{canvas.scale():,.0f})")
    return ids


def setup_style():
    apply_style()
    iface.mapCanvas().setExtent(s.eq.extent())
    wait(10)


def labels_page():
    label(LABELS["case"])
    def look(dialog):
        dialog.resize(980, 760)
        lw = dialog.findChild(QListWidget, "mOptionsListWidget")
        pages = [lw.item(i).text() for i in range(lw.count())]
        lw.setCurrentRow(pages.index("Labels"))
        wait(10)
        combos = [c for c in dialog.findChildren(QComboBox) if c.isVisible()]
        notes.append("labels page combos: " + " | ".join(f"{c.objectName()}: {[c.itemText(i) for i in range(c.count())][:12]} current '{c.currentText()}'" for c in combos))
        notes.append("labels page labels: " + " | ".join(w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 50))
        tabs = [w for w in dialog.findChildren(QListWidget) if w.isVisible() and w is not lw]
        for t in tabs:
            notes.append(f"list {t.objectName()}: " + " | ".join(t.item(i).text() or t.item(i).toolTip() for i in range(t.count())))
        boxes = [w for w in dialog.findChildren(QAbstractButton) if w.metaObject().className() == "QCheckBox" and w.text()]
        notes.append("checkboxes anywhere: " + " | ".join(f"{b.text()} [{b.objectName()}]" for b in boxes))
        allcombos = [c for c in dialog.findChildren(QComboBox) if c.objectName() in ("mOverlapHandlingComboBox", "mPlacementModeComboBox", "wrapCharacterEdit")]
        for c in dialog.findChildren(QComboBox):
            if "overlap" in c.objectName().lower():
                notes.append(f"{c.objectName()}: {[c.itemText(i) for i in range(c.count())]} current '{c.currentText()}'")
        dd = [b for b in dialog.findChildren(QAbstractButton) if b.metaObject().className() == "QgsPropertyOverrideButton"]
        notes.append("override buttons on the labels page: " + " | ".join(b.objectName() for b in dd if any(k in b.objectName().lower() for k in ("show", "priority", "size", "wrap"))))
        value = next((w for w in dialog.findChildren(QWidget) if w.isVisible() and w.metaObject().className() == "QgsFieldExpressionWidget"), None)
        if value:
            p = value.mapTo(dialog, QPoint(0, 0))
            (s.OUT / "07-labels-page.json").write_text(json.dumps({"value": [p.x(), p.y(), value.width(), value.height()]}), encoding="utf-8")
            notes.append("Value box shows: " + " | ".join(c.currentText()[:80] for c in value.findChildren(QComboBox)))
    s.snap_dialog("07-labels-page", lambda: iface.showLayerProperties(s.eq), look)


def every_place():
    label(LABELS["place"])
    placed("every place")
    s.snap("07-every-place", iface.mapCanvas())


def strong():
    iface.mapCanvas().setExtent(WHOLE)
    wait(10)
    label(LABELS["case"])
    ids = placed("M7+ on two lines")
    strong_ids = {f.id() for f in s.eq.getFeatures(QgsFeatureRequest(QgsExpression('"mag" >= 7')))}
    notes.append(f"  of these, M7+: {len(ids & strong_ids)} of {len(strong_ids)}; others {len(ids - strong_ids)}")
    s.snap("07-strong", iface.mapCanvas())
    from qgis.core import Qgis
    label(LABELS["case"], overlap=Qgis.LabelOverlapHandling.AllowOverlapIfRequired)
    placed("M7+, overlap if required")
    label(LABELS["case"], overlap=Qgis.LabelOverlapHandling.AllowOverlapAtNoCost)
    placed("M7+, overlap at no cost")


def sumatra():
    iface.mapCanvas().setExtent(SUMATRA)
    wait(10)
    label(LABELS["case"])
    placed("Sumatra, two lines")
    s.snap("07-sumatra-long", iface.mapCanvas())
    label(LABELS["wrapped"])
    placed("Sumatra, wrapped")
    s.snap("07-sumatra-wrapped", iface.mapCanvas())
    label(LABELS["html newline"], html=True)
    placed("Sumatra, html with newline")
    s.snap("07-sumatra-html-newline", iface.mapCanvas())
    label(LABELS["html bold"], html=True)
    placed("Sumatra, html with br, no span")
    s.snap("07-sumatra-html-bold", iface.mapCanvas())
    label(LABELS["html"], html=True)
    placed("Sumatra, html with br and span")
    s.snap("07-sumatra-html", iface.mapCanvas())
    label(LABELS["html"], html=True, size=SIZE, priority=PRIORITY)
    ids = placed("Sumatra, html, size and priority")
    big = {f.id() for f in s.eq.getFeatures(QgsFeatureRequest(QgsExpression('"mag" >= 8')))}
    notes.append(f"  M8+ labelled in Sumatra view: {len(ids & big)}")
    s.snap("07-sumatra-final", iface.mapCanvas())


def final():
    iface.mapCanvas().setExtent(WHOLE)
    wait(10)
    label(LABELS["html"], html=True)
    ids0 = placed("whole, html, no priority")
    label(LABELS["html"], html=True, size=SIZE, priority=PRIORITY)
    ids = placed("whole, html, size and priority")
    big = {f.id() for f in s.eq.getFeatures(QgsFeatureRequest(QgsExpression('"mag" >= 8')))}
    notes.append(f"  M8+ labelled: without priority {len(ids0 & big)}, with {len(ids & big)} of {len(big)}")
    s.snap("07-final")


def html_probe():
    iface.mapCanvas().setExtent(ACEH)
    wait(10)
    variants = {
        "b-br": "CASE WHEN \"id\" = 'official20041226005853450_30' THEN '<b>M9.1</b> 26 Dec 2004<br>second line' END",
        "b-br-span": "CASE WHEN \"id\" = 'official20041226005853450_30' THEN '<b>M9.1</b> 26 Dec 2004<br><span style=\"font-weight:normal\">second line</span>' END",
        "plain-br": "CASE WHEN \"id\" = 'official20041226005853450_30' THEN 'M9.1 26 Dec 2004<br>second line' END",
        "b-end-br": "CASE WHEN \"id\" = 'official20041226005853450_30' THEN 'second line<br><b>M9.1</b> 26 Dec 2004' END",
    }
    for name, text in variants.items():
        label(text, html=True, size="14")
        placed(f"html probe {name}")
        s.snap(f"07-probe-{name}", iface.mapCanvas())


def expressions():
    notes.append("expressions used: " + json.dumps(LABELS, ensure_ascii=False))


def write_notes():
    (s.OUT / "ch07-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


s.run("ch07", [s.light, setup, setup_style, labels_page, strong, sumatra, final, expressions, write_notes])
