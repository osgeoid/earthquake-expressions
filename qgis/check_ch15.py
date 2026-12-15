"""Measure what Chapter 15 says: a Python function for expressions (qgis/functions/earthquakes.py, the file of the
chapter), the town positions it helps to recover from the USGS `place` text, and the reference card of every
expression function the tutorial uses.

  python-qgis.bat qgis/check_ch15.py

The card is printed as a Markdown table at the end; the chapter carries a copy of it.
"""
import collections
import math
import re
import statistics
from pathlib import Path

from qgis.core import (QgsApplication, QgsDistanceArea, QgsExpression, QgsExpressionContext, QgsExpressionContextUtils,
                       QgsPointXY, QgsVectorLayer)

ROOT = Path(__file__).resolve().parents[1]
URI = "?type=csv&detectTypes=yes&xField=longitude&yField=latitude&crs=EPSG:4326&geomType=point"
UTM = "'EPSG:' || (if($y < 0, 32700, 32600) + floor(($x + 180) / 6) + 1)"
TOWN = ("with_variable('utm', " + UTM + ",\n"
        "with_variable('km', to_real(regexp_substr(\"place\", '^([0-9.]+) km')),\n"
        "with_variable('dir', regexp_substr(\"place\", ' km ([NSEW]+) of '),\n"
        "  transform(project(transform($geometry, 'EPSG:4326', @utm),\n"
        "                    @km * 1000, radians(compass_degrees(@dir) + 180)),\n"
        "            @utm, 'EPSG:4326'))))")
NAME = "regexp_substr(\"place\", ' of (.+)$')"

app = QgsApplication([], False)
app.initQgis()


def evaluate(layer, text):
    ctx = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(layer))
    e = QgsExpression(text)
    assert not e.hasParserError(), e.parserErrorString()
    for f in layer.getFeatures():
        ctx.setFeature(f)
        yield f, e.evaluate(ctx)


def main():
    e = QgsExpression("compass_degrees('NW')")
    print("--- 0. before the function is loaded:", e.hasParserError(), repr(e.parserErrorString()))
    code = (ROOT / "qgis" / "functions" / "earthquakes.py").read_text(encoding="utf-8")
    exec(compile(code, "earthquakes.py", "exec"), {})
    print("--- 1. compass_degrees")
    for t in ("compass_degrees('NW')", "compass_degrees('sse')", "compass_degrees('N')", "compass_degrees('NORTH')",
              "compass_degrees(NULL)", "compass_degrees(315)"):
        e = QgsExpression(t)
        print(f"   {t} -> {e.evaluate()!r} {e.evalErrorString()}")
    for t in ("compass_degrees('N', 'S')", "compass_degrees()"):
        e = QgsExpression(t)
        print(f"   {t}: parser error {e.hasParserError()} {e.parserErrorString()!r}; eval {e.evaluate()!r} {e.evalErrorString().split(':<pre>')[0]!r}")
    fn = QgsExpression.Functions()[QgsExpression.functionIndex("compass_degrees")]
    print("   group:", fn.groups(), "| parameters:", fn.params())

    print("--- 2. the place text, read back")
    lb = QgsVectorLayer(str(ROOT / "sample-data" / "lombok_2018.geojson"), "lombok_2018", "ogr")
    eq = QgsVectorLayer((ROOT / "sample-data" / "earthquakes.csv").as_uri() + URI, "earthquakes", "delimitedtext")
    for f, v in evaluate(lb, "regexp_substr(\"place\", ' km ([NSEW]+) of ')"):
        if f["id"] == "us1000g3ub":
            print("   us1000g3ub:", f["place"], "| dir", repr(v))
    d = QgsDistanceArea()
    d.setEllipsoid("WGS84")
    for layer in (lb, eq):
        names = dict((f.id(), v) for f, v in evaluate(layer, NAME))
        towns = collections.defaultdict(list)
        none = 0
        for f, g in evaluate(layer, TOWN):
            if g is None or g.isNull():
                none += 1
                continue
            towns[names[f.id()]].append(g.asPoint())
        print(f"   {layer.name()}: {layer.featureCount()} features, {layer.featureCount() - none} with a town position, "
              f"{none} without, {len(towns)} towns")
        for name, pts in sorted(towns.items(), key=lambda kv: -len(kv[1]))[:7]:
            mx, my = statistics.median(p.x() for p in pts), statistics.median(p.y() for p in pts)
            dist = sorted(d.measureLine(QgsPointXY(mx, my), p) / 1000 for p in pts)
            print(f"      {name}: n {len(pts)}, median position {mx:.3f} E, {abs(my):.3f} {'S' if my < 0 else 'N'}; km from it: median "
                  f"{dist[len(dist) // 2]:.1f}, max {dist[-1]:.1f}")
    kms = [v for f, v in evaluate(lb, "to_real(regexp_substr(\"place\", '^([0-9.]+) km'))")
           if v is not None and "Labuan Lombok" in f["place"]]
    print(f"   Labuan Lombok distances in the text: {min(kms)} to {max(kms)} km, all whole: {all(k == int(k) for k in kms)}")
    far = max(kms)
    print(f"   half a compass sector (11.25 deg) at {far:.0f} km: {2 * far * math.sin(math.radians(11.25)) / 2:.1f} km "
          f"sideways; rounding to whole km: 0.5 km")
    no = [f["place"] for f, v in evaluate(eq, "regexp_match(\"place\", '^[0-9.]+ km [NSEW]+ of ')") if not v]
    print(f"   earthquakes without 'N km DIR of': {len(no)}; most common:", collections.Counter(no).most_common(5))

    print("--- 3. reference card")
    funcs = {}
    n_funcs = 0
    for f in QgsExpression.Functions():
        if f.name().startswith("_") or not re.match(r"^[a-z_][a-z0-9_]*$", f.name()):
            continue
        n_funcs += 1
        groups = [g for g in f.groups() if g != "deprecated"] or f.groups()
        for name in [f.name()] + list(f.aliases()):
            funcs[name] = QgsExpression.group(groups[0]) if groups else ""
    funcs.pop("compass_degrees", None)
    used = collections.defaultdict(set)
    for qmd in sorted((ROOT / "en").glob("[01]*.qmd")):
        ch = int(qmd.name[:2])
        text = qmd.read_text(encoding="utf-8")
        code = "\n".join(re.findall(r"```.*?\n(.*?)```", text, re.S) + re.findall(r"`([^`\n]+)`", text))
        for name in set(re.findall(r"\b([a-z_][a-z0-9_]*)\s*\(", code)):
            if name in funcs:
                used[name].add(ch)
    print(f"   {len(used)} names used in chapters 1 to 15; QGIS 4.4 has {n_funcs} functions ({len(funcs)} names with aliases)")
    groups = collections.defaultdict(list)
    for name, chs in used.items():
        groups[funcs[name]].append((name, sorted(chs)))
    print("| Group | Functions (first chapter) |")
    print("|---|---|")
    for g in sorted(groups):
        items = sorted(groups[g], key=lambda x: x[0])
        print(f"| {g} | " + ", ".join(f"`{n}` ({c[0]})" for n, c in items) + " |")


main()
app.exitQgis()
