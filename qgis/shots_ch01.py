"""Screenshots of Chapter 1: the Delimited Text page for the catalogue, the map, the attribute table, the field
calculator (its parts, a NULL preview, Fields and Values with All Unique), and the table filtered to "depth" IS NULL.
Run with: python qgis/shoot.py ch01
"""
import json
import os
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, os.environ["SHOT_LIB"])
from qgis.core import QgsExpression, QgsFeatureRequest, QgsProject, QgsRectangle  # noqa: E402
from qgis.gui import QgsAttributeTableFilterModel, QgsCodeEditorExpression, QgsDualView, QgsFileWidget  # noqa: E402
from qgis.PyQt import sip  # noqa: E402
from qgis.PyQt.QtCore import QPoint, Qt  # noqa: E402
from qgis.PyQt.QtWidgets import (QAbstractButton, QApplication, QComboBox, QLabel, QLineEdit, QListWidget,  # noqa: E402
                                 QTreeView, QWidget)
from qgis.utils import iface  # noqa: E402

import shotlib as s  # noqa: E402

SAMPLE = Path(os.environ["SHOT_LIB"]).parent / "sample-data"
HOME = s.WORK / "gempa"
DATA = HOME / "data"
URI = "?type=csv&detectTypes=yes&xField=longitude&yField=latitude&crs=EPSG:4326&geomType=point"
notes = []
s.tables = []


def find(parent, cls):
    return [w for w in parent.findChildren(QWidget) if w.metaObject().className() == cls]


def folder():
    DATA.mkdir(parents=True)
    for name in ("earthquakes.csv", "indonesia.gpkg"):
        shutil.copy(SAMPLE / name, DATA)
    iface.messageBar().clearWidgets()
    iface.newProject()


def delimited_dialog():
    iface.openDataSourceManagerPage("delimitedtext")
    manager = next(w for w in QApplication.topLevelWidgets() if w.metaObject().className() == "QgsDataSourceManagerDialog")
    pages = manager.findChildren(QListWidget)[0]
    names = [pages.item(r).text() for r in range(pages.count())]
    pages.setCurrentRow(names.index("Delimited Text"))
    QApplication.processEvents()
    manager.resize(1000, 980)
    page = find(manager, "QgsDelimitedTextSourceSelect")[0]
    page.findChild(QgsFileWidget).setFilePath(str(DATA / "earthquakes.csv"))
    QApplication.processEvents()
    found = {}
    for name, value in (("delimiterCSV", True), ("cbxUseHeader", True), ("cbxDetectTypes", True), ("geomTypeXY", True)):
        w = page.findChild(QAbstractButton, name)
        found[name] = w.text() if w else None
        if w:
            w.setChecked(value)
    from qgis.gui import QgsCollapsibleGroupBox
    for g in find(page, "QgsCollapsibleGroupBox"):
        sip.cast(g, QgsCollapsibleGroupBox).setCollapsed(g.title() not in ("File Format", "Record and Fields Options", "Geometry Definition"))
    QApplication.processEvents()
    for name, value in (("cmbXField", "longitude"), ("cmbYField", "latitude")):
        combo = page.findChild(QComboBox, name)
        found[name] = combo.currentText() if combo else None
        if combo and combo.currentText() != value:
            combo.setCurrentText(value)
            found[name] += f" -> {combo.currentText()}"
    from qgis.core import QgsCoordinateReferenceSystem
    from qgis.gui import QgsProjectionSelectionWidget
    crs = find(page, "QgsProjectionSelectionWidget")
    if crs:
        widget = sip.cast(crs[0], QgsProjectionSelectionWidget)
        found["crs before"] = widget.crs().authid() or "none"
        widget.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
        found["crs after"] = widget.crs().authid()
    QApplication.processEvents()
    add = next((b for b in manager.findChildren(QAbstractButton) if b.text().replace("&", "") == "Add"), None)
    found["Add enabled"] = add.isEnabled() if add else None
    notes.append("delimited text groups: " + " | ".join(g.title() for g in find(page, "QgsCollapsibleGroupBox")))
    notes.append(f"delimited text page '{manager.windowTitle()}': " + " | ".join(f"{k}={v}" for k, v in found.items()))
    notes.append("delimited text buttons: " + " | ".join(sorted({b.text() for b in page.findChildren(QAbstractButton) if b.isVisible() and b.text()})))
    s.manager = manager


def delimited_picture():
    s.manager.grab().save(str(s.OUT / "01-delimited.png"))
    s.manager.close()


def watchdog():
    """If a step hangs, a dialog is usually waiting: save its picture and its texts every 15 seconds."""
    from qgis.PyQt.QtCore import QTimer

    def look():
        top = QApplication.activeModalWidget() or QApplication.activePopupWidget()
        if top is not None:
            top.grab().save(str(s.OUT / "ch01-hang.png"))
            texts = [w.text() for w in top.findChildren(QLabel) if w.text()]
            (s.OUT / "ch01-hang.txt").write_text(f"{top.metaObject().className()} '{top.windowTitle()}'\n" + "\n".join(texts), encoding="utf-8")
    s.dog = QTimer()
    s.dog.timeout.connect(look)
    s.dog.start(15000)


def load_provinces():
    # iface.addVectorLayer would ask which layer of the GeoPackage to add, even with layername= in the address
    from qgis.core import QgsVectorLayer
    s.prov = QgsVectorLayer(f"{DATA / 'indonesia.gpkg'}|layername=provinces", "provinces", "ogr")
    QgsProject.instance().addMapLayer(s.prov)


def load():
    from qgis.core import QgsVectorLayer
    s.eq = QgsVectorLayer((DATA / "earthquakes.csv").as_uri() + URI, "earthquakes", "delimitedtext")
    QgsProject.instance().addMapLayer(s.eq)
    sym = s.prov.renderer().symbol()
    sym.setColor(__import__("qgis.PyQt.QtGui", fromlist=["QColor"]).QColor("#e8e4da"))
    sym.symbolLayer(0).setStrokeColor(__import__("qgis.PyQt.QtGui", fromlist=["QColor"]).QColor("#9a9384"))
    s.prov.triggerRepaint()
    mark = s.eq.renderer().symbol()
    mark.setColor(__import__("qgis.PyQt.QtGui", fromlist=["QColor"]).QColor("#c0392b"))
    mark.setSize(0.9)
    mark.symbolLayer(0).setStrokeStyle(Qt.PenStyle.NoPen)
    s.eq.triggerRepaint()
    for layer in (s.prov, s.eq):
        iface.layerTreeView().refreshLayerSymbology(layer.id())
    iface.mapCanvas().setExtent(QgsRectangle(90, -15, 145, 10))
    iface.mapCanvas().refresh()
    iface.setActiveLayer(s.eq)
    notes.append(f"earthquakes: {s.eq.featureCount()} features, provider {s.eq.providerType()}; provinces {s.prov.featureCount()}")
    notes.append("types: " + " | ".join(f"{f.name()} {f.typeName()}" for f in s.eq.fields()))


def map_picture():
    root = QgsProject.instance().layerTreeRoot()
    root.findLayer(s.eq.id()).setCustomProperty("showFeatureCount", True)
    for _ in range(10):
        QApplication.processEvents()
        time.sleep(0.2)
    s.snap("01-map")


def dual(dialog):
    return sip.cast(find(dialog, "QgsDualView")[0], QgsDualView)


def table(name, filter_text=None, size=(1100, 420)):
    def step():
        for d in s.tables:
            d.close()
        dialog = iface.showAttributeTable(s.eq)
        s.tables = [dialog]
        dialog.resize(*size)
        if filter_text:
            ids = [f.id() for f in s.eq.getFeatures(QgsFeatureRequest(QgsExpression(filter_text)))]
            view = dual(dialog)
            view.setFilteredFeatures(ids)
            view.setFilterMode(QgsAttributeTableFilterModel.FilterMode.ShowFilteredList)
        for _ in range(10):
            QApplication.processEvents()
            time.sleep(0.1)
        dialog.grab().save(str(s.OUT / f"{name}.png"))
        model = dual(dialog).tableView().model()
        heads = [model.headerData(c, Qt.Orientation.Horizontal) for c in range(model.columnCount())]
        notes.append(f"{name}: title '{dialog.windowTitle()}', {model.rowCount()} rows; columns {heads[:8]}; first: "
                     + " | ".join(str(model.index(0, c).data()) for c in range(min(8, model.columnCount()))))
    step.__name__ = "table_" + name.replace("-", "_")
    return step


def close_tables():
    for d in s.tables:
        d.close()
    s.tables = []


def calculator(name, expression, field_values=None, pick=None):
    """Open the field calculator on earthquakes, type an expression, and record where its parts are."""
    def step():
        iface.setActiveLayer(s.eq)

        def look(dialog):
            dialog.resize(1000, 680)
            editor = sip.cast(find(dialog, "QgsCodeEditorExpression")[0], QgsCodeEditorExpression)
            editor.setText(expression)
            if field_values or pick:
                tree = find(dialog, "QgsExpressionTreeView")[0]
                tree = sip.cast(tree, QTreeView)
                model = tree.model()

                def walk(parent):
                    for r in range(model.rowCount(parent)):
                        index = model.index(r, 0, parent)
                        yield index
                        yield from walk(index)
                group, item = pick or ("Fields and Values", field_values)
                groups = [i for i in walk(tree.rootIndex()) if i.data() == group]
                if groups:
                    tree.expand(groups[0])
                target = next(i for i in walk(tree.rootIndex()) if i.data() == item and i.parent().data() == group)
                tree.scrollTo(target)
                tree.setCurrentIndex(target)
                tree.clicked.emit(target)
                for _ in range(5):
                    QApplication.processEvents()
                if field_values:
                    button = next((b for b in dialog.findChildren(QAbstractButton) if b.isVisible() and b.text().replace("&", "") == "All Unique"), None)
                    notes.append(f"{name}: All Unique button found: {button is not None}")
                    if button:
                        button.click()
            for _ in range(15):
                QApplication.processEvents()
                time.sleep(0.1)
            boxes = {}
            for key, cls in (("editor", "QgsCodeEditorExpression"), ("tree", "QgsExpressionTreeView"),
                             ("help", "QgsCodeEditorHTML"), ("help_browser", "QTextBrowser"), ("help_web", "QgsWebView")):
                for w in find(dialog, cls):
                    if w.isVisible():
                        p = w.mapTo(dialog, QPoint(0, 0))
                        boxes[key] = [p.x(), p.y(), w.width(), w.height()]
            for w in dialog.findChildren(QLabel):
                if w.isVisible() and w.objectName():
                    p = w.mapTo(dialog, QPoint(0, 0))
                    boxes[f"label:{w.objectName()}"] = [p.x(), p.y(), w.width(), w.height(), w.text()[:80]]
            for w in dialog.findChildren(QWidget):
                if w.isVisible() and w.objectName() in ("mVirtualFieldCheckBox", "mNewFieldGroupBox", "mUpdateExistingGroupBox",
                                                         "mOutputFieldNameLineEdit", "mOutputFieldTypeComboBox", "mValuesListView",
                                                         "mValuesWidget", "mFeaturePickerWidget", "mExpressionPreviewWidget",
                                                         "mOnlyUpdateSelectedCheckBox", "txtSearchEdit", "mValueListWidget"):
                    p = w.mapTo(dialog, QPoint(0, 0))
                    boxes[f"widget:{w.objectName()}"] = [p.x(), p.y(), w.width(), w.height()]
            (s.OUT / f"{name}.json").write_text(json.dumps(boxes, indent=1), encoding="utf-8")
            labels = [w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 90]
            lists = [w for w in dialog.findChildren(QWidget) if w.isVisible() and w.metaObject().className() in ("QListView", "QListWidget")]
            values = []
            for lv in lists:
                m = lv.model()
                values += [str(m.index(r, 0).data()) for r in range(min(m.rowCount(), 15))]
            notes.append(f"{name}: '{dialog.windowTitle()}' expression {expression!r}; labels: " + " | ".join(labels)
                         + ("; values: " + " | ".join(values) if field_values else ""))
            notes.append(f"{name}: checkboxes " + " | ".join(sorted({b.text() for b in dialog.findChildren(QAbstractButton)
                                                                         if b.isVisible() and b.text()})))
        s.snap_dialog(name, lambda: iface.actionOpenFieldCalculator().trigger(), look)
    step.__name__ = "calc_" + name.replace("-", "_")
    return step


def write_notes():
    close_tables()
    (s.OUT / "ch01-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


s.run("ch01", [s.light, watchdog, folder, delimited_dialog, delimited_picture, load_provinces, load, map_picture,
               table("01-table"), close_tables,
               calculator("01-calculator", '"mag"', pick=("Fields and Values", "mag")),
               calculator("01-null-preview", '"depth" * 1000'),
               calculator("01-values", '"magType"', field_values="magType"),
               calculator("01-coalesce", "coalesce(\"depth\" || ' km', 'depth unknown')", pick=("Conditionals", "coalesce")),
               table("01-no-depth", filter_text='"depth" IS NULL', size=(1100, 300)),
               write_notes])
