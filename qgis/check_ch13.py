"""Measure what Chapter 13 says: a GeoPackage layer of felt reports whose new features take their values from default
value expressions and are checked by constraints, an HTML map tip and an Open URL action on lombok_2018.

  python-qgis.bat qgis/check_ch13.py

Writes the empty layer `reports` into a temporary GeoPackage, sets the defaults and constraints of the chapter,
creates features at a point on Lombok and at a point at sea as the Add Point Feature tool would, validates them, and
expands the map tip and the action on the M6.9 of 5 August 2018. The numbers are in the ledger.
"""
import tempfile
from pathlib import Path

from qgis.core import (Qgis, QgsAction, QgsApplication, QgsDefaultValue, QgsExpression, QgsExpressionContext,
                       QgsExpressionContextUtils, QgsFeatureRequest, QgsField, QgsFieldConstraints, QgsFields,
                       QgsGeometry, QgsPointXY, QgsProject, QgsVectorFileWriter, QgsVectorLayer, QgsVectorLayerUtils,
                       QgsWkbTypes, QgsCoordinateReferenceSystem)
from qgis.PyQt.QtCore import QMetaType

ROOT = Path(__file__).resolve().parents[1]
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
POINTS = {"Lombok": (116.10, -8.58), "at sea": (116.40, -8.20)}

app = QgsApplication([], False)
app.initQgis()


def main():
    gpkg = ROOT / "sample-data" / "indonesia.gpkg"
    prov = QgsVectorLayer(f"{gpkg}|layername=provinces", "provinces", "ogr")
    lb = QgsVectorLayer(str(ROOT / "sample-data" / "lombok_2018.geojson"), "lombok_2018", "ogr")
    for layer in (prov, lb):
        assert layer.isValid()
        QgsProject.instance().addMapLayer(layer)

    print("--- 1. the layer reports")
    fields = QgsFields()
    for name, kind in (("reported", QMetaType.Type.QDateTime), ("shaking", QMetaType.Type.QString),
                       ("province", QMetaType.Type.QString), ("quake", QMetaType.Type.QString), ("km", QMetaType.Type.Double)):
        fields.append(QgsField(name, kind))
    path = Path(tempfile.mkdtemp()) / "gempa_reports.gpkg"
    options = QgsVectorFileWriter.SaveVectorOptions()
    options.layerName = "reports"
    options.driverName = "GPKG"
    writer = QgsVectorFileWriter.create(str(path), fields, QgsWkbTypes.Type.Point, QgsCoordinateReferenceSystem("EPSG:4326"),
                                        QgsProject.instance().transformContext(), options)
    del writer
    rep = QgsVectorLayer(f"{path}|layername=reports", "reports", "ogr")
    assert rep.isValid()
    QgsProject.instance().addMapLayer(rep)
    print("   fields:", [(f.name(), f.typeName()) for f in rep.fields()])
    for name, text in DEFAULTS.items():
        rep.setDefaultValueDefinition(rep.fields().indexOf(name), QgsDefaultValue(text))
    for name, (text, desc) in CONSTRAINTS.items():
        rep.setConstraintExpression(rep.fields().indexOf(name), text, desc)
    rep.setFieldConstraint(rep.fields().indexOf("shaking"), QgsFieldConstraints.Constraint.ConstraintNotNull)

    print("--- 2. new features, as the Add Point Feature tool makes them")
    for label, (x, y) in POINTS.items():
        ctx = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(rep))
        f = QgsVectorLayerUtils.createFeature(rep, QgsGeometry.fromPointXY(QgsPointXY(x, y)), {}, ctx)
        vals = {n: f[n] for n in ("reported", "province", "quake", "km")}
        vals["reported"] = vals["reported"].toString("yyyy-MM-dd HH:mm t") if vals["reported"] else None
        print(f"   {label} ({x} E, {-y} S): {vals}")
        for shaking in (None, "strong", "very strong"):
            f["shaking"] = shaking
            report = []
            for name in ("reported", "shaking", "province"):
                ok, errors = QgsVectorLayerUtils.validateAttribute(rep, f, rep.fields().indexOf(name))
                report.append(f"{name} {'ok' if ok else errors}")
            print(f"      shaking {shaking!r}: " + "; ".join(report))
    ctx = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(rep))
    f = QgsVectorLayerUtils.createFeature(rep, QgsGeometry.fromPointXY(QgsPointXY(*POINTS["Lombok"])), {}, ctx)
    print("   km check, expression on its own:", None)
    m6 = [g for g in lb.getFeatures(QgsFeatureRequest().setFilterExpression('"mag" >= 6'))]
    print("   M6+ titles:", [(g["title"], round(g.geometry().asPoint().x(), 4), round(g.geometry().asPoint().y(), 4)) for g in m6])
    rep.startEditing()
    f["shaking"] = "strong"
    print("   addFeature:", rep.addFeature(f), "| commit:", rep.commitChanges(), "| features:", rep.featureCount())

    fid = next(rep.getFeatures()).id()
    rep.startEditing()
    rep.changeGeometry(fid, QgsGeometry.fromPointXY(QgsPointXY(115.20, -8.65)))
    rep.commitChanges()
    g = next(rep.getFeatures())
    print("   moved to 115.20 E, 8.65 S: province", repr(g["province"]), "| there:",
          [p["wadmpr"] for p in prov.getFeatures() if p.geometry().contains(QgsGeometry.fromPointXY(QgsPointXY(115.20, -8.65)))])
    print("--- 3. map tip on lombok_2018:")
    print("   " + MAPTIP.replace("\n", "\n   "))
    m69 = next(lb.getFeatures(QgsFeatureRequest().setFilterExpression("\"id\" = 'us1000g3ub'")))
    ctx = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(lb))
    ctx.setFeature(m69)
    print("   expanded on us1000g3ub:", repr(QgsExpression.replaceExpressionText(MAPTIP, ctx)))
    for k in ("felt", "cdi", "mmi", "url", "alert", "tsunami"):
        print(f"   {k} on us1000g3ub: {m69[k]!r}")
    print("   felt NULL in lombok_2018:", sum(1 for g in lb.getFeatures() if g["felt"] is None), "of", lb.featureCount())

    print("--- 4. action")
    action = QgsAction(Qgis.AttributeActionType.OpenUrl, "USGS event page", '[% "url" %]')
    print("   expanded on us1000g3ub:", repr(QgsExpression.replaceExpressionText(action.command(), ctx)))
    print("   action types:", [t.name for t in Qgis.AttributeActionType])


main()
app.exitQgis()
