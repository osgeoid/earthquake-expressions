"""Measure what Chapter 3 says: text and numbers.

  python-qgis.bat qgis/check_ch03.py

Loads sample-data/earthquakes.csv as Chapter 1 does, with the virtual field `depth_text` of Chapter 1, and prints what
each expression of the chapter returns on three earthquakes (the Lombok M6.9 of 2018, the Pundong M6.3 of 2006 and
the M9.1 of 2004), and as counts over all 46,805. Also checks which province holds the Pundong earthquake. The numbers
are in the ledger.
"""
from pathlib import Path

from qgis.core import (QgsApplication, QgsExpression, QgsExpressionContext, QgsExpressionContextUtils, QgsField,
                       QgsFeatureRequest, QgsVectorLayer)
from qgis.PyQt.QtCore import QMetaType

ROOT = Path(__file__).resolve().parents[1]
URI = "?type=csv&detectTypes=yes&xField=longitude&yField=latitude&crs=EPSG:4326&geomType=point"
DEPTH_TEXT = "coalesce(\"depth\" || ' km', 'depth unknown')"
# The expressions of the chapter that become virtual fields
FIELDS = {
    "distance_km": r"""to_int(regexp_substr("place", '^(\\d+) km'))""",
    "direction": r"""regexp_substr("place", '^\\d+ km ([NSEW]+) of')""",
    "town": r"""regexp_substr("place", ' of (.+),')""",
    "country": r"""regexp_substr("place", ',\\s*([^,]+)$')""",
}
# The forms the chapter ends with: no backslashes, and NULL where the pattern does not match
FINAL = {
    "distance_km": r"""to_int(nullif(regexp_substr("place", '^([0-9]+) km'), ''))""",
    "direction": r"""nullif(regexp_substr("place", '^[0-9]+ km ([NSEW]+) of'), '')""",
    "town": r"""nullif(regexp_substr("place", '^[0-9]+ km [NSEW]+ of (.+),'), '')""",
    "country": r"""nullif(regexp_replace(regexp_substr("place", ', ([^,]+)$'), ' Earthquake$', ''), '')""",
}
COUNTRY_CLEAN = r"""regexp_replace(regexp_substr("place", ',\\s*([^,]+)$'), ' Earthquake$', '')"""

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
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


def show(layer, fid, expressions):
    f = next(layer.getFeatures(QgsFeatureRequest(QgsExpression(f"\"id\" = '{fid}'"))))
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(layer))
    context.setFeature(f)
    print(f"{fid}: {f['time'].toString('yyyy-MM-dd hh:mm:ss')} UTC, mag {f['mag']}, depth {f['depth']}, "
          f"lon {f['longitude']}, lat {f['latitude']}, place '{f['place']}'")
    for text in expressions:
        e = QgsExpression(text)
        value = e.evaluate(context)
        error = e.parserErrorString() or e.evalErrorString()
        print(f"  {text:70} -> {value!r}" + (f"   [error: {error}]" if error else ""))


def main():
    eq = QgsVectorLayer((ROOT / "sample-data" / "earthquakes.csv").as_uri() + URI, "earthquakes", "delimitedtext")
    assert eq.isValid() and eq.featureCount() == 46805
    eq.addExpressionField(DEPTH_TEXT, QgsField("depth_text", QMetaType.Type.QString))

    lombok = [
        "\"place\"", "length(\"place\")", "upper(\"place\")", "lower(\"place\")", "title(lower(\"place\"))",
        "left(\"place\", 5)", "right(\"place\", 9)", "substr(\"place\", 4, 2)", "substr(\"place\", -9)",
        "strpos(\"place\", ' of ')", "substr(\"place\", strpos(\"place\", ' of ') + 4)",
        "replace(\"place\", 'Indonesia', 'ID')", "'M' || \"mag\" || ', ' || \"depth\" || ' km'",
        "concat('M', \"mag\", ', ', \"depth\", ' km')", "format('M%1, %2 km deep', \"mag\", \"depth\")",
        "format('%2 km deep, M%1', \"mag\", \"depth\")",
        FIELDS["distance_km"], FIELDS["direction"], FIELDS["town"], FIELDS["country"],
        r"""regexp_substr("place", '^(\d+) km')""", r"""regexp_substr("place", '^([0-9]+) km')""",
        r"""regexp_substr("place", '^\\d+')""", r"""regexp_match("place", 'Lombok')""",
        "to_int('36')", "to_int('36 km')", "to_real('6.9')", "to_string(\"mag\")", "\"mag\" || ''",
        "to_int(\"mag\")", "round(\"mag\")", "floor(\"mag\")", "ceil(\"mag\")", "\"depth_text\"",
        r"""to_real(regexp_substr("depth_text", '([0-9.]+)'))""",
        "to_dms(\"latitude\", 'y', 0)", "to_dms(\"longitude\", 'x', 0)", "to_dms(\"latitude\", 'y', 2)",
        "to_dms(\"latitude\", 'y', 0, 'suffix')", "to_dms(\"latitude\", 'y', 0, 'aligned')",
        "to_dms(\"latitude\", 'y', 0, 'decimal')", "to_dm(\"latitude\", 'y', 1)",
        "replace(to_dms(\"latitude\", 'y', 0), 'S', ' LS')", "replace(to_dms(\"longitude\", 'x', 0), 'E', ' BT')",
        "format_number(\"latitude\", 3)", "round(\"latitude\", 2)",
    ]
    show(eq, "us1000g3ub", lombok)
    numbers = [
        "\"mag\" - 6.3", "10 ^ (\"mag\" - 6.3)", "32 ^ (\"mag\" - 6.3)", "32 ^ (9.1 - 6.3)", "10 ^ (9.1 - 6.3)",
        "round(32 ^ (9.1 - 6.3))", "round(10 ^ (9.1 - 6.3))", "log10(1000)", "log10(16384)", "log10(16384) / log10(32)",
        "log(32, 16384)", "exp(1)", "sqrt(16)", "abs(-3)", "pi()", "power(2, 3)",
        "round(\"mag\" ^ 2, 2)", "round(82.80999999999999, 2)", "format_number(46805)", "format_number(46805, 0)",
        "format_number(1234.5678, 2)", "format_number(16384, 0, 'id')", "format_number(1234.5678, 2, 'id')",
        "format_number(0.5, 3, trim_trailing_zeroes:=true)", "round(6.75, 1)", "round(6.85, 1)", "round(6.65, 1)",
        "round(6.25, 1)", "round(2.5)", "round(3.5)", "round(-2.5)", "round(1234.5, -2)",
        "\"place\"", COUNTRY_CLEAN,
    ]
    show(eq, "usp000ej1c", numbers)
    show(eq, "official20041226005853450_30", ["\"place\"", FIELDS["country"], COUNTRY_CLEAN,
                                                                         FIELDS["distance_km"], "round(\"mag\" ^ 2, 2)"])

    print("counts over all 46,805:")
    for text in [r"""regexp_match("place", '^\\d+ km [NSEW]+ of .+')""",
                 r"""NOT regexp_match("place", '^\\d+ km [NSEW]+ of .+')""",
                 "\"place\" LIKE '% km % of %'", "strpos(\"place\", ',') = 0", "\"place\" NOT LIKE '%,%'",
                 "\"place\" LIKE '%Earthquake'", "\"place\" LIKE '%Indonesia'", "\"place\" LIKE '%Indonesia%'",
                 f"{FIELDS['country']} = 'Indonesia'", f"{COUNTRY_CLEAN} = 'Indonesia'",
                 f"{FIELDS['country']} IS NULL", f"{FIELDS['distance_km']} IS NULL",
                 f"{FIELDS['distance_km']} > 200", f"{FIELDS['distance_km']} = 0",
                 "\"mag\" <> round(\"mag\", 1)", "length(\"place\") > 40", "\"place\" ILIKE '% of Labuan Lombok%'",
                 f"{FIELDS['town']} = 'Labuan Lombok'", f"{FIELDS['town']} LIKE '%,%'"]:
        print(f"  {text:90} keeps {count(eq, text)}")
    print("country:", groups(eq, FIELDS["country"]))
    print("country cleaned:", groups(eq, COUNTRY_CLEAN))
    print("direction:", groups(eq, FIELDS["direction"]))
    towns = groups(eq, FIELDS["town"])
    print("distinct towns:", len(towns) - (1 if None in towns else 0), "| top:", list(towns.items())[:12])
    print("places without a comma, top:", list(groups(eq, "if(strpos(\"place\", ',') = 0, \"place\", NULL)").items())[:8])
    print("mags with two decimals, top:", list(groups(eq, "if(\"mag\" <> round(\"mag\", 1), \"mag\", NULL)").items())[:8])
    for name, text in FIELDS.items():
        eq.addExpressionField(text, QgsField(name, QMetaType.Type.QString if name in ("direction", "town", "country")
                                             else QMetaType.Type.Int))
    print("final forms:")
    for name, text in FINAL.items():
        print(f"  {name}: {text}: IS NULL keeps {count(eq, text + ' IS NULL')}")
    print("  loose town pattern on 'south of Java, Indonesia' style places:",
          count(eq, "NOT regexp_match(\"place\", '^[0-9]+ km') AND regexp_substr(\"place\", ' of (.+),') <> ''"))
    print("  town with a comma inside:", count(eq, FINAL["town"] + " LIKE '%,%'"))
    show(eq, "official20041226005853450_30", list(FINAL.values()))
    show(eq, "us1000g3ub", list(FINAL.values()) + ["to_int(6.4)", "to_int(6.5)", "to_int(-6.5)", "to_int(6.9)",
        "replace(to_dms(\"latitude\", 'y', 0, 'suffix'), 'S', ' LS')",
        "replace(to_dms(\"longitude\", 'x', 0, 'suffix'), 'E', ' BT')",
        "to_dms(\"latitude\", 'y', 0, 'suffix') || ', ' || to_dms(\"longitude\", 'x', 0, 'suffix')",
        "'\\d'", "length('\\d')", "length('\\\\d')", "regexp_substr('abc 12', '[0-9]+')", "regexp_substr('abc 12', '\\\\d+')"])
    towns = groups(eq, FINAL["town"])
    print("distinct towns (NULL left out):", len([k for k in towns if k is not None]))
    print("country final:", groups(eq, FINAL["country"]))

    bajo = next(eq.getFeatures(QgsFeatureRequest(QgsExpression("\"place\" = '36 km NW of Labuan Bajo, Indonesia'"))))
    rounded = ["format('M%1, %2 km deep', \"mag\", \"depth\")",
               "format('M%1, %2 km deep', round(\"mag\", 1), round(\"depth\"))",
               "format('M%1, %2 km deep', format_number(\"mag\", 1), format_number(\"depth\", 0))"]
    show(eq, bajo["id"], rounded)
    show(eq, "us1000g3ub", rounded + ["to_int('36 km')"])
    from qgis.core import QgsGeometry, QgsPointXY
    provinces = QgsVectorLayer(str(ROOT / "sample-data" / "indonesia.gpkg") + "|layername=provinces", "p", "ogr")
    pundong = next(eq.getFeatures(QgsFeatureRequest(QgsExpression("\"id\" = 'usp000ej1c'"))))
    inside = [p["wadmpr"] for p in provinces.getFeatures() if p.geometry().contains(pundong.geometry())]
    print("province holding usp000ej1c:", inside)
    print("as fields: country = 'Indonesia' keeps", count(eq, "\"country\" = 'Indonesia'"),
          "| distance_km > 200 keeps", count(eq, "\"distance_km\" > 200"))


main()
app.exitQgis()
