"""Measure what Chapter 9 says: time on the map, the temporal filter, and the age of an earthquake in a frame.

  python-qgis.bat qgis/check_ch09.py

Loads sample-data/earthquakes.csv with the layer filter of Chapter 5, gives it the temporal settings of the chapter,
asks QGIS for the filter each frame uses, counts what passes, evaluates the map time variables for a frame, and
renders one earthquake to see which clock the renderer follows. The numbers are in the ledger.
"""
from pathlib import Path

from qgis.core import (Qgis, QgsApplication, QgsDateTimeRange, QgsExpression, QgsExpressionContext,
                       QgsExpressionContextUtils, QgsFeatureRequest, QgsMapRendererSequentialJob, QgsMapSettings,
                       QgsMarkerSymbol, QgsRectangle, QgsSingleSymbolRenderer, QgsVectorLayer,
                       QgsVectorLayerTemporalContext)
from qgis.PyQt.QtCore import QDate, QDateTime, QSize, QTime, Qt
from qgis.PyQt.QtGui import QColor

ROOT = Path(__file__).resolve().parents[1]
URI = "?type=csv&detectTypes=yes&xField=longitude&yField=latitude&crs=EPSG:4326&geomType=point"
LOMBOK = '"longitude" BETWEEN 115.5 AND 117.2 AND "latitude" BETWEEN -9.2 AND -7.8'
START, END = '"time"', "\"time\" + to_interval('30 days')"
FADE = "scale_linear(day(@map_end_time - \"time\"), 0, 30, 255, 40)"
M69 = {"5 August": "us1000g3ub", "19 August": "us1000gda5"}
LATE = "us1000gdkn"                     # 2018-08-19 23:29:55 UTC, which is 20 August 06:29 WIB

app = QgsApplication([], False)
app.initQgis()


def day_range(spec):
    a, b = QDateTime(QDate(2018, 8, 19), QTime(0, 0)), QDateTime(QDate(2018, 8, 20), QTime(0, 0))
    if spec == "UTC":
        a.setTimeSpec(Qt.TimeSpec.UTC)
        b.setTimeSpec(Qt.TimeSpec.UTC)
    return QgsDateTimeRange(a, b)


def ids(layer, expression):
    return [f["id"] for f in layer.getFeatures(QgsFeatureRequest().setFilterExpression(expression))]


def evaluate(layer, feature, text, settings=None):
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(layer))
    if settings:
        context.appendScope(QgsExpressionContextUtils.mapSettingsScope(settings))
    context.setFeature(feature)
    e = QgsExpression(text)
    v = e.evaluate(context)
    return f"ERROR {e.evalErrorString()}" if e.hasEvalError() else v


def feature(layer, fid):
    return next(layer.getFeatures(QgsFeatureRequest().setFilterExpression(f"\"id\" = '{fid}'")))


def drawn(layer, fid, spec):
    """Render a box of 0.02 degrees around one earthquake for the frame of 19 August; True if anything is drawn."""
    f = feature(layer, fid)
    p = f.geometry().asPoint()
    settings = QgsMapSettings()
    settings.setLayers([layer])
    settings.setDestinationCrs(layer.crs())
    settings.setExtent(QgsRectangle(p.x() - 0.01, p.y() - 0.01, p.x() + 0.01, p.y() + 0.01))
    settings.setOutputSize(QSize(40, 40))
    settings.setBackgroundColor(QColor("white"))
    settings.setIsTemporal(True)
    settings.setTemporalRange(day_range(spec))
    job = QgsMapRendererSequentialJob(settings)
    job.start()
    job.waitForFinished()
    image = job.renderedImage()
    return any(image.pixelColor(x, y) != QColor("white") for x in range(40) for y in range(40))


def main():
    eq = QgsVectorLayer((ROOT / "sample-data" / "earthquakes.csv").as_uri() + URI, "earthquakes", "delimitedtext")
    eq.setSubsetString('"longitude" >= 92')
    assert eq.featureCount() == 46804
    print("field time:", eq.fields().field("time").typeName(), "| value of", M69["5 August"], ":",
          feature(eq, M69["5 August"])["time"].toString(Qt.DateFormat.ISODateWithMs))
    lombok = ids(eq, LOMBOK + " AND year(\"time\") = 2018 AND month(\"time\") BETWEEN 7 AND 9")
    print(f"Lombok box, July to September 2018: {len(lombok)} earthquakes")
    tp = eq.temporalProperties()
    tp.setIsActive(True)
    context = QgsVectorLayerTemporalContext()
    context.setLayer(eq)
    for spec in ("LocalTime", "UTC"):
        print(f"--- frame 19 August 2018, 00:00 to 24:00, time spec {spec}")
        tp.setMode(Qgis.VectorTemporalMode.FeatureDateTimeInstantFromField)
        tp.setStartField("time")
        f1 = tp.createFilterString(context, day_range(spec))
        tp.setMode(Qgis.VectorTemporalMode.FeatureDateTimeStartAndEndFromExpressions)
        tp.setStartExpression(START)
        tp.setEndExpression(END)
        f2 = tp.createFilterString(context, day_range(spec))
        for name, flt in (("single field", f1), ("expressions, 30 days", f2)):
            whole = ids(eq, flt)
            box = ids(eq, f"({flt}) AND {LOMBOK}")
            both = [k for k, v in M69.items() if v in whole]
            print(f"{name}: filter {flt}\n   {len(whole)} in the layer, {len(box)} in the Lombok box; M6.9 shown: {both}")
        settings = QgsMapSettings()
        settings.setIsTemporal(True)
        settings.setTemporalRange(day_range(spec))
        f = feature(eq, M69["5 August"])
        for text in ("@map_start_time", "@map_end_time", "@map_interval", "format_date(@map_start_time, 'd MMMM yyyy')",
                     "@map_end_time - \"time\"", "day(@map_end_time - \"time\")", FADE):
            print(f"   on 5 August M6.9: {text} = {evaluate(eq, f, text, settings)}")
        tp.setMode(Qgis.VectorTemporalMode.FeatureDateTimeInstantFromField)
        print(f"   {LATE} (19 August 23:29:55 UTC) drawn in the single-field frame: {drawn(eq, LATE, spec)}")
    f = feature(eq, LATE)
    for text in ("make_datetime(2018,8,20,0,0,0)", "\"time\" <= make_datetime(2018,8,20,0,0,0)",
                 "\"time\" <= to_datetime('2018-08-20T00:00:00+07:00')"):
        print(f"on {LATE}: {text} = {evaluate(eq, f, text)}")
    for text in ("scale_linear(45, 0, 30, 255, 40)", "scale_linear(-1, 0, 30, 255, 40)", "to_interval('30 days')",
                 "day(to_interval('30 days'))", "set_color_part('255,0,0,255', 'alpha', 100)"):
        print(f"{text} = {evaluate(eq, f, text)}")


main()
app.exitQgis()
