"""Screenshots of Chapter 3: format and regexp_substr in the field calculator, the help of regexp_substr, the values
of the virtual field country, and the attribute table with the fields taken out of place.
Run with: python qgis/shoot.py ch03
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
LOMBOK = "us1000g3ub"
FIELDS = [
    ("distance_km", "to_int(nullif(regexp_substr(\"place\", '^([0-9]+) km'), ''))", QMetaType.Type.Int),
    ("town", "nullif(regexp_substr(\"place\", '^[0-9]+ km [NSEW]+ of (.+),'), '')", QMetaType.Type.QString),
    ("country", "nullif(regexp_replace(regexp_substr(\"place\", ', ([^,]+)$'), ' Earthquake$', ''), '')",
     QMetaType.Type.QString),
]
notes = []
s.tables = []


def find(parent, cls):
    return [w for w in parent.findChildren(QWidget) if w.metaObject().className() == cls]


def setup():
    DATA.mkdir(parents=True)
    shutil.copy(SAMPLE / "earthquakes.csv", DATA)
    iface.newProject()
    s.eq = QgsVectorLayer((DATA / "earthquakes.csv").as_uri() + URI, "earthquakes", "delimitedtext")
    QgsProject.instance().addMapLayer(s.eq)
    iface.setActiveLayer(s.eq)


def display_name():
    """The chapter has the reader set the display name of the layer to "place", so the Feature box lists places."""
    def look(dialog):
        from qgis.PyQt.QtWidgets import QListWidget
        pages = [dialog.findChild(QListWidget).item(i).text() for i in range(dialog.findChild(QListWidget).count())]
        notes.append("layer properties pages: " + " | ".join(pages))
        lw = dialog.findChild(QListWidget)
        lw.setCurrentRow(pages.index("Display"))
        for _ in range(10):
            QApplication.processEvents()
            time.sleep(0.1)
        notes.append("Display page labels: " + " | ".join(w.text() for w in dialog.findChildren(QLabel) if w.isVisible() and w.text() and len(w.text()) < 60)
                     + " ; group boxes: " + " | ".join(w.title() for w in dialog.findChildren(QWidget) if w.isVisible() and hasattr(w, "title") and w.metaObject().className().endswith("GroupBox")))
    s.snap_dialog("03-probe-properties", lambda: iface.showLayerProperties(s.eq), look)


def set_display():
    s.eq.setDisplayExpression('"place"')
    (s.OUT / "03-probe-properties.png").unlink(missing_ok=True)


def add_fields():
    for name, expression, kind in FIELDS:
        s.eq.addExpressionField(expression, QgsField(name, kind))
    config = s.eq.attributeTableConfig()
    keep = {"mag", "place", "distance_km", "town", "country"}
    widths = {"mag": 40, "place": 235, "distance_km": 80, "town": 100, "country": 130}
    columns = config.columns()
    for c in columns:
        c.hidden = c.type == QgsAttributeTableConfig.Type.Action or c.name not in keep
        c.width = widths.get(c.name, -1)
    order = ["mag", "place", "distance_km", "town", "country"]
    columns.sort(key=lambda c: order.index(c.name) if c.name in order else 99)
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
                fid = next(s.eq.getFeatures(QgsFeatureRequest(QgsExpression(f"\"id\" = '{feature}'")))).id()
                combo = picker.findChild(QComboBox)
                combo.setFocus()
                combo.lineEdit().selectAll()
                QTest.keyClicks(combo.lineEdit(), "36 km NW of Labuan Lombok")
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


def write_notes():
    (s.OUT / "ch03-checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


s.run("ch03", [s.light, setup, display_name, set_display,
               calculator("03-format", "format('M%1, %2 km deep', \"mag\", \"depth\")", feature=LOMBOK),
               calculator("03-regexp", FIELDS[1][1], pick=("String", "regexp_substr"), feature=LOMBOK,
                          field=("town", "Text (string)")),
               add_fields,
               calculator("03-country-values", '"country"', field_values="country"),
               table("03-table", filter_text='"mag" >= 7 AND year("time") >= 2015', size=(1100, 420)),
               close_tables, write_notes])
