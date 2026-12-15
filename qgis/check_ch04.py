"""Measure what Chapter 4 says: dates, times and time zones.

  python-qgis.bat qgis/check_ch04.py

Loads sample-data/earthquakes.csv as Chapter 1 does and prints what each date expression of the chapter returns on a
few earthquakes (the Lombok sequence of 2018, the first earthquake of 1900, the M9.1 of 2004), and counts over all
46,805. "Today" is fixed at 2026-12-15 so the results can be repeated. The numbers are in the ledger.
"""
from pathlib import Path

from qgis.core import (QgsApplication, QgsExpression, QgsExpressionContext, QgsExpressionContextUtils,
                       QgsFeatureRequest, QgsVectorLayer)

ROOT = Path(__file__).resolve().parents[1]
URI = "?type=csv&detectTypes=yes&xField=longitude&yField=latitude&crs=EPSG:4326&geomType=point"
TODAY = "to_datetime('2026-12-15 00:00:00')"
WITA = "convert_timezone(\"time\", timezone_from_id('Asia/Makassar'))"
WIB = "convert_timezone(\"time\", timezone_from_id('Asia/Jakarta'))"
WIT = "convert_timezone(\"time\", timezone_from_id('Asia/Jayapura'))"

app = QgsApplication([], False)
app.initQgis()


def count(layer, expression):
    e = QgsExpression(expression)
    assert not e.hasParserError(), (expression, e.parserErrorString())
    return sum(1 for _ in layer.getFeatures(QgsFeatureRequest(e)))


def groups(layer, expression):
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(layer))
    e = QgsExpression(expression)
    e.prepare(context)
    out = {}
    for f in layer.getFeatures():
        context.setFeature(f)
        v = e.evaluate(context)
        out[v] = out.get(v, 0) + 1
    return out


def show(layer, fid, expressions):
    f = next(layer.getFeatures(QgsFeatureRequest(QgsExpression(f"\"id\" = '{fid}'"))))
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(layer))
    context.setFeature(f)
    print(f"{fid}: mag {f['mag']}, place '{f['place']}', time {f['time'].toString('yyyy-MM-dd HH:mm:ss.zzz t')} "
          f"(timeSpec {int(f['time'].timeSpec().value) if hasattr(f['time'].timeSpec(), 'value') else f['time'].timeSpec()})")
    for text in expressions:
        e = QgsExpression(text)
        value = e.evaluate(context)
        if hasattr(value, "toString") and not isinstance(value, str):
            value = f"{type(value).__name__} {value.toString('yyyy-MM-dd HH:mm:ss.zzz t') if hasattr(value, 'timeSpec') else value.toString()}"
        error = e.parserErrorString() or e.evalErrorString()
        print(f"  {text:78} -> {value!r}" + (f"   [error: {error}]" if error else ""))


def main():
    eq = QgsVectorLayer((ROOT / "sample-data" / "earthquakes.csv").as_uri() + URI, "earthquakes", "delimitedtext")
    assert eq.isValid() and eq.featureCount() == 46805
    field = eq.fields().field("time")
    print(f"time field: type {field.typeName()} / {field.type()}")

    basic = ['"time"', 'to_string("time")', '"time" || \'\'', 'year("time")', 'month("time")', 'day("time")',
             'hour("time")', 'minute("time")', 'second("time")', 'day_of_week("time")', 'week("time")',
             "format_date(\"time\", 'yyyy-MM-dd HH:mm:ss')", "format_date(\"time\", 'yyyy-MM-dd HH:mm:ss t')",
             "format_date(\"time\", 'd MMMM yyyy')", "format_date(\"time\", 'dddd d MMMM yyyy', 'id')",
             "format_date(\"time\", 'dddd, d MMMM yyyy', 'en')", "format_date(\"time\", 'ddd d MMM yy HH:mm')",
             "format_date(\"time\", 'dd/MM/yyyy')",
             WITA, f"format_date({WITA}, 'yyyy-MM-dd HH:mm:ss t')", f"format_date({WIB}, 'yyyy-MM-dd HH:mm:ss t')",
             f"format_date({WIT}, 'yyyy-MM-dd HH:mm:ss t')", f"hour({WITA})", f"day({WITA})", f"day_of_week({WITA})",
             f"format_date({WITA}, 'dddd d MMMM yyyy, HH:mm t', 'id')",
             "timezone_from_id('Asia/Makassar')", "timezone_id(timezone_from_id('Asia/Makassar'))",
             "timezone_from_id('WITA')", "timezone_from_id('UTC+8')", "timezone_from_id('Asia/Ujung_Pandang')",
             f"convert_timezone(\"time\", timezone_from_id('UTC+08:00'))",
             f"format_date(convert_timezone(\"time\", timezone_from_id('UTC+08:00')), 'yyyy-MM-dd HH:mm:ss t')",
             '"time" + to_interval(\'8 hours\')', "format_date(\"time\" + to_interval('8 hours'), 'yyyy-MM-dd HH:mm:ss t')",
             f"{WITA} = \"time\"", f"{WITA} - \"time\"",
             f"age({TODAY}, \"time\")", f"year(age({TODAY}, \"time\"))", f"day(age({TODAY}, \"time\"))",
             f"floor(year(age({TODAY}, \"time\")))", f"to_int(day(age({TODAY}, \"time\")))",
             "epoch(\"time\")", "datetime_from_epoch(1533469598630)",
             "format_date(datetime_from_epoch(1533469598630), 'yyyy-MM-dd HH:mm:ss.zzz t')",
             "make_datetime(2018, 8, 5, 11, 46, 38.63)",
             "format_date(make_datetime(2018, 8, 5, 11, 46, 38.63), 'yyyy-MM-dd HH:mm:ss t')",
             "\"time\" >= make_datetime(2018, 8, 5, 0, 0, 0)", "\"time\" >= '2018-08-05'", "\"time\" >= to_datetime('2018-08-05')",
             "to_date(\"time\")", "to_time(\"time\")", "to_date('2018-08-05')", "to_datetime('5/8/2018')",
             "to_datetime('5/8/2018', 'd/M/yyyy')", "make_date(2018, 8, 5)", "make_interval(hours:=8)",
             "to_interval('1 day') + to_interval('8 hours')", "now() > \"time\""]
    show(eq, "us1000g3ub", basic)
    show(eq, "us2000ggbs", ["\"time\"", f"format_date({WITA}, 'yyyy-MM-dd HH:mm:ss t')", "day(\"time\")", f"day({WITA})",
                            f"format_date({WITA}, 'dddd d MMMM yyyy', 'id')", "format_date(\"time\", 'dddd d MMMM yyyy')"])
    first = next(eq.getFeatures())
    show(eq, first["id"], ["\"time\"", f"format_date({WIB}, 'yyyy-MM-dd HH:mm:ss t')",
                           f"format_date({WITA}, 'yyyy-MM-dd HH:mm:ss t')", f"{WIB} - \"time\"",
                           "format_date(\"time\", 'yyyy-MM-dd HH:mm:ss')", "format_date(\"time\", 'yy-MM-dd')",
                           f"age({TODAY}, \"time\")", f"floor(year(age({TODAY}, \"time\")))"])
    show(eq, "official20041226005853450_30", ["\"time\"", f"format_date({WIB}, 'yyyy-MM-dd HH:mm:ss t')",
                                              f"format_date({WIB}, 'dddd d MMMM yyyy, HH:mm', 'id')",
                                              f"floor(year(age({TODAY}, \"time\")))"])
    # One earthquake from each period of the Jakarta zone history, to see which offsets QGIS uses
    for y in (1920, 1935, 1943, 1946, 1949, 1955, 1970, 1987, 1990):
        f = next(eq.getFeatures(QgsFeatureRequest(QgsExpression(f'year("time") = {y}'))), None)
        if f is not None:
            show(eq, f["id"], [f"format_date({WIB}, 'yyyy-MM-dd HH:mm:ss t')", f"{WIB} - \"time\"",
                               f"format_date({WITA}, 'yyyy-MM-dd HH:mm:ss t')",
                               f"format_date(convert_timezone(\"time\", timezone_from_id('Asia/Pontianak')), 'yyyy-MM-dd HH:mm:ss t')"])

    show(eq, "us2000ggbs", ['day_of_week("time")', "format_date(\"time\", 'dddd')"])
    provinces = QgsVectorLayer(str(ROOT / "sample-data" / "indonesia.gpkg") + "|layername=provinces", "p", "ogr")
    for fid in ("us2000ggbs", "us1000g3ub"):
        f = next(eq.getFeatures(QgsFeatureRequest(QgsExpression(f"\"id\" = '{fid}'"))))
        inside = [p["wadmpr"] for p in provinces.getFeatures() if p.geometry().contains(f.geometry())]
        print(f"province holding {fid}: {inside}")
    print("counts over all 46,805:")
    for text in ["year(\"time\") = 2018", "year(\"time\") >= 1988",
                 "\"time\" >= make_datetime(2018, 7, 28, 0, 0, 0) AND \"time\" < make_datetime(2018, 9, 1, 0, 0, 0) AND \"place\" ILIKE '%lombok%'",
                 "\"place\" ILIKE '%lombok%' AND year(\"time\") = 2018",
                 "\"place\" ILIKE '%lombok%' AND year(\"time\") = 2018 AND month(\"time\") = 8",
                 f"day({WIB}) <> day(\"time\")", f"format_date({WIB}, 'yyyy-MM-dd') <> format_date(\"time\", 'yyyy-MM-dd')",
                 "hour(\"time\") >= 17", "hour(\"time\") < 17",
                 f"year({WIB}) <> year(\"time\")",
                 "day_of_week(\"time\") = 0", "day_of_week(\"time\") = 6",
                 "\"time\" >= '2018-08-05'", "\"time\" >= to_datetime('2018-08-05')", "\"time\" >= make_datetime(2018, 8, 5, 0, 0, 0)",
                 "\"time\" > make_datetime(2025, 12, 31, 23, 59, 59)", "\"updated\" > \"time\"",
                 f"floor(year(age({TODAY}, \"time\"))) < 10", f"age({TODAY}, \"time\") < to_interval('10 years')"]:
        print(f"  {text:110} keeps {count(eq, text)}")
    print("UTC hour (0-23):", dict(sorted(groups(eq, 'hour("time")').items())))
    print("WIB hour (0-23):", dict(sorted(groups(eq, f'hour({WIB})').items())))
    print("day of week UTC (0 = Sunday):", dict(sorted(groups(eq, 'day_of_week("time")').items())))
    lombok = [(f["time"], f["mag"], f["place"]) for f in eq.getFeatures(QgsFeatureRequest(QgsExpression(
        "\"place\" ILIKE '%lombok%' AND year(\"time\") = 2018 AND \"mag\" >= 6")))]
    print("Lombok 2018 M6+:", [(t.toString("yyyy-MM-dd HH:mm:ss"), m, p) for t, m, p in lombok])


main()
app.exitQgis()
