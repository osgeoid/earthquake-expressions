"""Screenshots of Chapter 2: Select by Expression and the count in the status bar, the field calculator with the CASE
of the depth classes, and the map categorized by depth class with the count of each class in the Layers panel.
Also records, for Chapter 1, what the map shows right after the catalogue is added to an empty project.
Run with: python qgis/shoot.py ch02
"""
import os
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, os.environ["SHOT_LIB"])
from qgis.core import (QgsCategorizedSymbolRenderer, QgsField, QgsMarkerSymbol, QgsProject, QgsRectangle,  # noqa: E402
                       QgsRendererCategory, QgsVectorLayer)
from qgis.gui import QgsCodeEditorExpression  # noqa: E402
from qgis.PyQt import sip  # noqa: E402
from qgis.PyQt.QtCore import QMetaType, QPoint  # noqa: E402
from qgis.PyQt.QtWidgets import QAction, QApplication, QLabel, QWidget  # noqa: E402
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
notes = []


def wait(n=10):
    for _ in range(n):
        QApplication.processEvents()
        time.sleep(0.2)


def find(parent, cls):
    return [w for w in parent.findChildren(QWidget) if w.metaObject().className() == cls]


def setup():
    DATA.mkdir(parents=True)
    for name in ("earthquakes.csv", "indonesia.gpkg"):
        shutil.copy(SAMPLE / name, DATA)
    iface.newProject()
    s.eq = QgsVectorLayer((DATA / "earthquakes.csv").as_uri() + URI, "earthquakes", "delimitedtext")
    QgsProject.instance().addMapLayer(s.eq)
    iface.setActiveLayer(s.eq)


def first_view():
    """What the reader of Chapter 1 sees after adding the catalogue first: the map zoomed to the whole layer."""
    wait()
    e = iface.mapCanvas().extent()
    notes.append(f"extent after adding the catalogue to an empty project: {e.xMinimum():.1f} to {e.xMaximum():.1f} E, "
                 f"{e.yMinimum():.1f} to {e.yMaximum():.1f} N; layer extent {s.eq.extent().toString(1)}")
    notes.append(f"zoom action text: '{iface.actionZoomToLayers().text()}'; select by expression: '"
                 + next((a.text() for a in iface.mainWindow().findChildren(QAction) if a.objectName() == "mActionSelectByExpression"), "?") + "'")
    iface.messageBar().clearWidgets()
    wait(3)
    s.snap("02-whole-layer")
    s.prov = QgsVectorLayer(f"{DATA / 'indonesia.gpkg'}|layername=provinces", "provinces", "ogr")
    QgsProject.instance().addMapLayer(s.prov)
    from qgis.PyQt.QtGui import QColor
    sym = s.prov.renderer().symbol()
    sym.setColor(QColor("#e8e4da"))
    sym.symbolLayer(0).setStrokeColor(QColor("#9a9384"))
    root = QgsProject.instance().layerTreeRoot()
    node = root.findLayer(s.prov.id())
    clone = node.clone()
    root.insertChildNode(-1, clone)                # provinces below the earthquakes
    node.parent().removeChildNode(node)
    iface.mapCanvas().setExtent(QgsRectangle(90, -15, 145, 10))
    iface.mapCanvas().refresh()


def select_dialog():
    action = next(a for a in iface.mainWindow().findChildren(QAction) if a.objectName() == "mActionSelectByExpression")
    action.trigger()
    wait(5)
    dialog = next(w for w in QApplication.topLevelWidgets() if w.isVisible() and w.metaObject().className() == "QgsExpressionSelectionDialog")
    dialog.resize(1000, 600)
    editor = sip.cast(find(dialog, "QgsCodeEditorExpression")[0], QgsCodeEditorExpression)
    editor.setText("\"magType\" ILIKE 'mb'")
    wait(8)
    notes.append(f"select dialog '{dialog.windowTitle()}': " + " | ".join(w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 80)
                 + "; buttons: " + " | ".join(sorted({b.text() for b in dialog.findChildren(QWidget) if hasattr(b, 'text') and b.metaObject().className() in ('QPushButton', 'QToolButton') and b.isVisible() and b.text()})))
    dialog.grab().save(str(s.OUT / "02-select-dialog.png"))
    s.dialog = dialog


def select_run():
    s.dialog.close()
    s.eq.selectByExpression("\"magType\" ILIKE 'mb'")
    wait(10)
    bar = iface.mainWindow().statusBar()
    label = next((w for w in bar.findChildren(QLabel) if w.isVisible() and "selected" in w.text()), None)
    notes.append(f"selected {s.eq.selectedFeatureCount()}; status text: '{label.text() if label else bar.currentMessage()}'")
    s.snap("02-status-count")
    # where the message is, for the crop
    import json
    box = None
    if label:
        p = label.mapTo(iface.mainWindow(), QPoint(0, 0))
        box = [p.x(), p.y(), label.width(), label.height()]
    raw = s.OUT / "02-status-count.json"
    parts = json.loads(raw.read_text(encoding="utf-8"))
    parts["message"] = box
    raw.write_text(json.dumps(parts, indent=1), encoding="utf-8")
    s.eq.removeSelection()


def calculator():
    def look(dialog):
        dialog.resize(1000, 680)
        editor = sip.cast(find(dialog, "QgsCodeEditorExpression")[0], QgsCodeEditorExpression)
        editor.setText(DEPTH_CLASS)
        from qgis.PyQt.QtWidgets import QComboBox, QLineEdit, QSpinBox
        dialog.findChild(QLineEdit, "mOutputFieldNameLineEdit").setText("depth_class")
        types = dialog.findChild(QComboBox, "mOutputFieldTypeComboBox")
        text_type = next(i for i in range(types.count()) if types.itemText(i).startswith("Text"))
        types.setCurrentIndex(text_type)
        types.activated.emit(text_type)        # what a click in the list sends; setCurrentIndex alone does not
        wait(8)
        width = dialog.findChild(QSpinBox, "mOutputFieldWidthSpinBox")
        notes.append("calculator types: " + " | ".join(types.itemText(i) for i in range(types.count())))
        notes.append(f"Output field length after choosing {types.currentText()}: value {width.value()}, enabled {width.isEnabled()}")
        notes.append("calculator CASE preview: " + " | ".join(w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.objectName() == "mPreviewLabel"))
    s.snap_dialog("02-case", lambda: iface.actionOpenFieldCalculator().trigger(), look)


def calculator_default_length():
    """Make the field with the length the dialog offers, to see what happens to 'intermediate'."""
    def make(dialog):
        from qgis.PyQt.QtWidgets import QComboBox, QLineEdit, QSpinBox
        editor = sip.cast(find(dialog, "QgsCodeEditorExpression")[0], QgsCodeEditorExpression)
        editor.setText(DEPTH_CLASS)
        dialog.findChild(QLineEdit, "mOutputFieldNameLineEdit").setText("depth_test")
        types = dialog.findChild(QComboBox, "mOutputFieldTypeComboBox")
        text_type = next(i for i in range(types.count()) if types.itemText(i).startswith("Text"))
        types.setCurrentIndex(text_type)
        types.activated.emit(text_type)
        wait(3)
        notes.append("default length with Text: " + str(dialog.findChild(QSpinBox, "mOutputFieldWidthSpinBox").value()))
        dialog.accept()
    s.snap_dialog("02-length-test", lambda: iface.actionOpenFieldCalculator().trigger(), make)


def length_result():
    wait(5)
    from qgis.core import QgsExpression, QgsFeatureRequest
    i = s.eq.fields().indexOf("depth_test")
    values = {}
    for f in s.eq.getFeatures():
        values[f[i]] = values.get(f[i], 0) + 1
    n = sum(1 for _ in s.eq.getFeatures(QgsFeatureRequest(QgsExpression("\"depth_test\" = 'intermediate'"))))
    notes.append(f"field calculator with default length: length {s.eq.fields().field(i).length()}, values {values}; "
                 f"filter = 'intermediate' keeps {n}")
    s.eq.removeExpressionField(i)
    (s.OUT / "02-length-test.png").unlink(missing_ok=True)


def classes():
    s.eq.addExpressionField(DEPTH_CLASS, QgsField("depth_class", QMetaType.Type.QString))
    categories = []
    for value, colour in COLOURS.items():
        symbol = QgsMarkerSymbol.createSimple({"name": "circle", "color": colour, "size": "1", "outline_style": "no"})
        categories.append(QgsRendererCategory(value, symbol, value))
    s.eq.setRenderer(QgsCategorizedSymbolRenderer("depth_class", categories))
    root = QgsProject.instance().layerTreeRoot()
    root.findLayer(s.eq.id()).setCustomProperty("showFeatureCount", True)
    root.findLayer(s.eq.id()).setExpanded(True)
    s.eq.triggerRepaint()
    iface.layerTreeView().refreshLayerSymbology(s.eq.id())
    wait(15)


def classes_picture():
    wait(10)
    s.snap("02-depth-classes")
    from qgis.core import QgsLayerTreeModel
    model = iface.layerTreeView().layerTreeModel()
    node = QgsProject.instance().layerTreeRoot().findLayer(s.eq.id())
    legend = [n.data() for n in [model.index(r, 0, model.node2index(node)) for r in range(model.rowCount(model.node2index(node)))]]
    notes.append("legend rows: " + " | ".join(str(x) for x in legend))


def menus():
    """Where the actions the chapter names live, and their shortcuts."""
    from qgis.PyQt.QtWidgets import QMenu, QToolBar
    def paths(action):
        out = []
        for menu in iface.mainWindow().findChildren(QMenu):
            if action in menu.actions():
                chain, m = [menu.title().replace("&", "")], menu
                while isinstance(m.parent(), QMenu):
                    m = m.parent()
                    chain.insert(0, m.title().replace("&", ""))
                out.append(" > ".join(chain))
        bars = [b.objectName() for b in iface.mainWindow().findChildren(QToolBar) if action in b.actions()]
        return f"menus {out}, toolbars {bars}, shortcut '{action.shortcut().toString()}'"
    for name in ("mActionSelectByExpression", "mActionDeselectAll", "mActionDeselectActiveLayer", "mActionOpenFieldCalculator"):
        a = next((x for x in iface.mainWindow().findChildren(QAction) if x.objectName() == name), None)
        notes.append(f"{name} '{a.text() if a else None}': " + (paths(a) if a else "not found"))
    for a in iface.mainWindow().findChildren(QAction):
        if "selectbyexpression" in a.objectName().lower() or "select by expression" in a.text().lower().replace("&", ""):
            notes.append(f"  action {a.objectName()} '{a.text()}'")
    notes.append(f"display expression of earthquakes: '{s.eq.displayExpression()}'")
    from qgis.gui import QgsCategorizedSymbolRendererWidget
    from qgis.core import QgsStyle
    w = QgsCategorizedSymbolRendererWidget(s.eq, QgsStyle.defaultStyle(), s.eq.renderer())
    w.resize(600, 500); w.show(); wait(5)
    buttons = [(b.text(), b.mapTo(w, QPoint(0, 0)).x(), b.mapTo(w, QPoint(0, 0)).y()) for b in w.findChildren(QWidget)
               if b.metaObject().className() in ("QPushButton", "QToolButton") and b.isVisible() and b.text()]
    notes.append(f"categorized widget buttons (text, x, y) in 600x500: {buttons}")
    w.grab().save(str(s.OUT / "02-probe-categorized.png"))
    w.close()


def write_notes():
    (s.OUT / "ch02-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


s.run("ch02", [s.light, setup, first_view, select_dialog, select_run, calculator, calculator_default_length, length_result, classes, classes_picture, menus, write_notes])
