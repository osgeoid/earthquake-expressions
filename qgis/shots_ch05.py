"""Screenshots of Chapter 5: the layer filter dialog, the Layers panel with the filter and the decade counts, the
selection modes of Select by Expression, num_selected in the preview, and saving a user expression.
Run with: python qgis/shoot.py ch05
"""
import json
import os
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, os.environ["SHOT_LIB"])
from qgis.core import (QgsAttributeTableConfig, QgsExpression, QgsFeatureRequest, QgsField, QgsProject,  # noqa: E402
                       QgsVectorLayer)
from qgis.gui import (QgsAttributeTableFilterModel, QgsCodeEditorExpression, QgsDualView,  # noqa: E402
                      QgsFeaturePickerWidget)
from qgis.PyQt import sip  # noqa: E402
from qgis.PyQt.QtCore import QMetaType, QPoint, Qt  # noqa: E402
from qgis.PyQt.QtWidgets import (QAbstractButton, QApplication, QComboBox, QLabel, QLineEdit,  # noqa: E402
                                 QTreeView, QWidget)
from qgis.PyQt.QtTest import QTest  # noqa: E402
from qgis.utils import iface  # noqa: E402

import shotlib as s  # noqa: E402

SAMPLE = Path(os.environ["SHOT_LIB"]).parent / "sample-data"
DATA = s.WORK / "gempa" / "data"
URI = "?type=csv&detectTypes=yes&xField=longitude&yField=latitude&crs=EPSG:4326&geomType=point"
from qgis.PyQt.QtCore import QTimer  # noqa: E402

DECADE = 'year("time") // 10 * 10'
WIB = "format_date(convert_timezone(\"time\", timezone_from_id('Asia/Jakarta')), 'yyyy-MM-dd HH:mm') || ' WIB'"
notes = []
s.tables = []


def find(parent, cls):
    return [w for w in parent.findChildren(QWidget) if w.metaObject().className() == cls]


def wait(n=10):
    for _ in range(n):
        QApplication.processEvents()
        time.sleep(0.1)


def setup():
    iface.messageBar().clearWidgets()
    DATA.mkdir(parents=True)
    shutil.copy(SAMPLE / "earthquakes.csv", DATA)
    iface.newProject()
    s.eq = QgsVectorLayer((DATA / "earthquakes.csv").as_uri() + URI, "earthquakes", "delimitedtext")
    QgsProject.instance().addMapLayer(s.eq)
    iface.setActiveLayer(s.eq)
    s.eq.setDisplayExpression('"place"')                       # as Chapter 3 leaves it
    columns_for("time", "mag", "place", widths={"time": 175, "mag": 40, "place": 280})


def columns_for(*names, widths=None):
    config = s.eq.attributeTableConfig()
    config.update(s.eq.fields())                   # take in virtual fields added since
    columns = config.columns()
    for c in columns:
        c.hidden = c.type == QgsAttributeTableConfig.Type.Action or c.name not in names
        c.width = (widths or {}).get(c.name, -1)
    columns.sort(key=lambda c: names.index(c.name) if c.name in names else 99)
    config.setColumns(columns)
    s.eq.setAttributeTableConfig(config)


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


def calculator(name, expression, field_values=None, pick=None, feature=None, field=None):
    """Open the field calculator on earthquakes, type an expression, and record where its parts are."""
    def step():
        iface.setActiveLayer(s.eq)

        def look(dialog):
            dialog.resize(1000, 680)
            editor = sip.cast(find(dialog, "QgsCodeEditorExpression")[0], QgsCodeEditorExpression)
            editor.setText(expression)
            if field:
                dialog.findChild(QLineEdit, "mOutputFieldNameLineEdit").setText(field[0])
                types = dialog.findChild(QComboBox, "mOutputFieldTypeComboBox")
                i = next(i for i in range(types.count()) if types.itemText(i).startswith(field[1]))
                types.setCurrentIndex(i)
                types.activated.emit(i)
            if feature:
                picker = sip.cast(find(dialog, "QgsFeaturePickerWidget")[0], QgsFeaturePickerWidget)
                for _ in range(30):                 # the picker loads its features in the background
                    QApplication.processEvents()
                    time.sleep(0.1)
                fid = next(s.eq.getFeatures(QgsFeatureRequest(QgsExpression(f"\"place\" LIKE '{feature}%'")))).id()
                combo = picker.findChild(QComboBox)
                combo.setFocus()
                combo.lineEdit().selectAll()
                QTest.keyClicks(combo.lineEdit(), feature)
                for _ in range(40):
                    QApplication.processEvents()
                    time.sleep(0.1)
                popup = combo.view()
                shown = [str(popup.model().index(r, 0).data()) for r in range(min(popup.model().rowCount(), 8))]
                notes.append(f"{name}: typed into Feature, list shows {shown}")
                QTest.keyClick(combo.lineEdit(), Qt.Key.Key_Return)
                for _ in range(30):
                    QApplication.processEvents()
                    time.sleep(0.1)
                notes.append(f"{name}: picker on {picker.feature().id()} (wanted {fid}), place '{picker.feature()['place'] if picker.feature().isValid() else None}'")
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


def actions():
    from qgis.PyQt.QtWidgets import QAction, QMenu
    for a in iface.mainWindow().findChildren(QAction):
        t = a.text().replace("&", "")
        if "ilter" in t and a.objectName():
            menus = [m.title().replace("&", "") for m in iface.mainWindow().findChildren(QMenu) if a in m.actions()]
            notes.append(f"action {a.objectName()} '{t}' in {menus} shortcut '{a.shortcut().toString()}'")


def filter_dialog():
    from qgis.PyQt.QtWidgets import QAction
    action = next(a for a in iface.mainWindow().findChildren(QAction) if a.objectName() == "mActionLayerSubsetString")

    def look(dialog):
        dialog.resize(900, 560)
        notes.append(f"filter dialog class {dialog.metaObject().className()} title '{dialog.windowTitle()}'; labels: "
                     + " | ".join(w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 70)
                     + "; buttons: " + " | ".join(sorted({b.text() for b in dialog.findChildren(QAbstractButton) if b.isVisible() and b.text()})))
        edits = [w for w in dialog.findChildren(QWidget) if w.isVisible() and w.metaObject().className() in ("QTextEdit", "QPlainTextEdit", "QgsCodeEditorSQL", "QgsCodeEditorExpression", "QgsCodeEditor")]
        notes.append("filter dialog editors: " + " | ".join(w.metaObject().className() for w in edits))
        for w in edits:
            if hasattr(w, "setText"):
                w.setText('"longitude" >= 92')
            else:
                w.setPlainText('"longitude" >= 92')
        wait(5)

        def read_box():
            box = QApplication.activeModalWidget()
            notes.append(f"Test: '{box.windowTitle()}': " + " | ".join(w.text() for w in box.findChildren(QLabel) if w.text()))
            box.accept()
        QTimer.singleShot(1500, read_box)
        next(b for b in dialog.findChildren(QAbstractButton) if b.text().replace("&", "") == "Test").click()
        wait(5)
    s.snap_dialog("05-filter", action.trigger, look)


def apply_filter():
    s.eq.setSubsetString('"longitude" >= 92')
    root = QgsProject.instance().layerTreeRoot()
    root.findLayer(s.eq.id()).setCustomProperty("showFeatureCount", True)
    s.eq.addExpressionField(DECADE, QgsField("decade", QMetaType.Type.Int))
    from qgis.core import QgsCategorizedSymbolRenderer, QgsMarkerSymbol, QgsRendererCategory
    from qgis.PyQt.QtGui import QColor
    categories = []
    decades = sorted({f["decade"] for f in s.eq.getFeatures()})
    for i, d in enumerate(decades):
        shade = int(220 - 200 * i / (len(decades) - 1))
        symbol = QgsMarkerSymbol.createSimple({"name": "circle", "color": QColor(shade, shade, 255 - shade // 3).name(), "size": "1", "outline_style": "no"})
        categories.append(QgsRendererCategory(d, symbol, str(d)))
    s.eq.setRenderer(QgsCategorizedSymbolRenderer("decade", categories))
    root.findLayer(s.eq.id()).setCustomProperty("showFeatureCount", False)
    root.findLayer(s.eq.id()).setCustomProperty("showFeatureCount", True)
    root.findLayer(s.eq.id()).setExpanded(True)
    s.eq.triggerRepaint()
    iface.layerTreeView().refreshLayerSymbology(s.eq.id())
    iface.mapCanvas().setExtent(s.eq.extent())
    iface.mapCanvas().refresh()
    wait(20)


def panel_picture():
    s.eq.setRenderer(s.eq.renderer().clone())       # counting started with the first renderer does not finish
    s.eq.countSymbolFeatures()
    for _ in range(60):
        wait(5)
        model = iface.layerTreeView().layerTreeModel()
        index = model.node2index(QgsProject.instance().layerTreeRoot().findLayer(s.eq.id()))
        if "N/A" not in str(model.index(0, 0, index).data()):
            break
    s.snap("05-decades")
    model = iface.layerTreeView().layerTreeModel()
    node = QgsProject.instance().layerTreeRoot().findLayer(s.eq.id())
    index = model.node2index(node)
    notes.append("layer row: " + str(index.data()) + "; legend: " + " | ".join(str(model.index(r, 0, index).data()) for r in range(model.rowCount(index))))


def legend_rows():
    model = iface.layerTreeView().layerTreeModel()
    index = model.node2index(QgsProject.instance().layerTreeRoot().findLayer(s.eq.id()))
    return " | ".join(str(model.index(r, 0, index).data()) for r in range(min(4, model.rowCount(index))))


def count_probe():
    """Do the legend counts appear without the layer filter, and with it on a stored field?"""
    s.eq.setSubsetString("")
    s.eq.countSymbolFeatures()
    wait(60)
    notes.append(f"probe, no filter: {s.eq.featureCount()} features; legend {legend_rows()}")
    from qgis.core import QgsCategorizedSymbolRenderer, QgsMarkerSymbol, QgsRendererCategory
    cats = [QgsRendererCategory(v, QgsMarkerSymbol.createSimple({"name": "circle", "size": "1"}), v) for v in ("mb", "mww", "mwc")]
    old = s.eq.renderer().clone()
    s.eq.setSubsetString('"longitude" >= 92')
    s.eq.setRenderer(QgsCategorizedSymbolRenderer("magType", cats))
    s.eq.countSymbolFeatures()
    wait(60)
    notes.append(f"probe, filter, stored field magType: legend {legend_rows()}")
    s.eq.setRenderer(old)
    s.eq.countSymbolFeatures()
    wait(60)
    notes.append(f"probe, filter, decade again: legend {legend_rows()}")


def select_modes():
    from qgis.PyQt.QtWidgets import QAction, QToolButton
    action = next(a for a in iface.mainWindow().findChildren(QAction) if a.objectName() == "mActionSelectByExpression")
    action.trigger()
    wait(5)
    dialog = next(w for w in QApplication.topLevelWidgets() if w.isVisible() and w.metaObject().className() == "QgsExpressionSelectionDialog")
    for b in dialog.findChildren(QAbstractButton):
        menu = b.menu() if hasattr(b, "menu") else None
        notes.append(f"button {b.metaObject().className()} '{b.text()}' visible {b.isVisible()} menu {bool(menu)}"
                     + (": " + " | ".join(a.text() for a in menu.actions() if a.text()) if menu else ""))
    for a in dialog.findChildren(QAction):
        if a.text():
            notes.append(f"  dialog action '{a.text()}'")
    dialog.close()
    s.eq.selectByExpression('"mag" >= 8')
    wait(5)
    notes.append(f"selected {s.eq.selectedFeatureCount()} with mag >= 8")


def write_notes():
    (s.OUT / "ch05-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


def store():
    """Save the WIB expression as a user expression, through the dialog the button opens."""
    def look(dialog):
        dialog.resize(1000, 680)
        editor = sip.cast(find(dialog, "QgsCodeEditorExpression")[0], QgsCodeEditorExpression)
        editor.setText(WIB)
        wait(5)
        tips = [(b.toolTip(), b.objectName()) for b in dialog.findChildren(QAbstractButton) if b.isVisible() and b.toolTip()]
        notes.append("expression buttons: " + " | ".join(f"{t} [{n}]" for t, n in tips if "xpression" in t))
        button = next(b for b in dialog.findChildren(QAbstractButton) if b.isVisible() and "user expressions" in b.toolTip().lower() and "add" in b.toolTip().lower())
        p = button.mapTo(dialog, QPoint(0, 0))
        tree_widget = find(dialog, "QgsExpressionTreeView")[0]
        q = tree_widget.mapTo(dialog, QPoint(0, 0))
        (s.OUT / "05-user-expression.json").write_text(json.dumps({"save": [p.x(), p.y(), button.width(), button.height()],
                                                                   "tree": [q.x(), q.y(), tree_widget.width(), tree_widget.height()]}), encoding="utf-8")

        def fill():
            d = QApplication.activeModalWidget()
            notes.append(f"store dialog '{d.windowTitle()}' class {d.metaObject().className()}; labels: "
                         + " | ".join(w.text() for w in d.findChildren(QLabel) if w.isVisible() and w.text()))
            line = next(w for w in d.findChildren(QLineEdit) if w.isVisible())
            line.setText("WIB time")
            wait(3)
            d.grab().save(str(s.OUT / "05-store.png"))
            d.accept()
        QTimer.singleShot(1500, fill)
        button.click()
        wait(10)
        tree = sip.cast(find(dialog, "QgsExpressionTreeView")[0], QTreeView)
        model = tree.model()

        def walk(parent):
            for r in range(model.rowCount(parent)):
                index = model.index(r, 0, parent)
                yield index
                yield from walk(index)
        items = [(i.parent().data(), i.data()) for i in walk(tree.rootIndex()) if i.data() == "WIB time"]
        notes.append(f"user expression in tree: {items}")
        group = next(i for i in walk(tree.rootIndex()) if i.data() == "User expressions")
        tree.expand(group)
        target = next(i for i in walk(tree.rootIndex()) if i.data() == "WIB time")
        tree.scrollTo(target)
        tree.setCurrentIndex(target)
        tree.clicked.emit(target)
        editor.setText("num_selected()")
        wait(15)
        notes.append("num_selected preview: " + " | ".join(w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.objectName() == "mPreviewLabel"))
    s.snap_dialog("05-user-expression", lambda: iface.actionOpenFieldCalculator().trigger(), look)


def stored_where():
    from qgis.core import QgsApplication as A, QgsSettings
    QgsSettings().sync()
    folder = Path(A.qgisSettingsDirPath())
    notes.append("ini files: " + " | ".join(str(p.relative_to(folder)) for p in folder.rglob("*.ini")))
    hits = []
    for p in folder.rglob("*.ini"):
        text = p.read_text(encoding="utf-8", errors="replace")
        if "WIB time" in text or "WIB%20time" in text:
            for line in text.splitlines():
                if "WIB" in line:
                    notes.append(f"  ini line: {line[:200]}")
            hits.append(str(p.relative_to(folder)))
    notes.append(f"settings folder {folder.name}; files holding 'WIB time': {hits}")


s.run("ch05", [s.light, setup, actions, filter_dialog, apply_filter, panel_picture, select_modes, store, stored_where,
               write_notes])
