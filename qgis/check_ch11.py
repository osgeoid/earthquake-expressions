"""Measure what Chapter 11 says: the Lombok sequence of 2018 as main shocks and their aftershocks, a relation from
earthquakes to lombok_2018, arrays over the related features, and all six bands of Slab2 read with arrays.

  python-qgis.bat qgis/check_ch11.py

Loads sample-data/earthquakes.csv with the layer filter of Chapter 5, sample-data/lombok_2018.geojson and
slab2_depth.tif into a project, adds the virtual field `main` and the relation of the chapter, evaluates the
expressions of the chapter, and counts the same things again in plain Python. The numbers are in the ledger.
"""
import collections
import datetime as dt
import sys
import time
from pathlib import Path

from qgis.core import (QgsApplication, QgsExpression, QgsExpressionContext, QgsExpressionContextUtils, QgsFeatureRequest, QgsField,
                       QgsProject, QgsRasterLayer, QgsRelation, QgsVectorLayer)
from qgis.PyQt.QtCore import QMetaType

ROOT = Path(__file__).resolve().parents[1]
URI = "?type=csv&detectTypes=yes&xField=longitude&yField=latitude&crs=EPSG:4326&geomType=point"
MAIN = ("array_last(aggregate('lombok_2018', 'array_agg', \"id\",\n"
        "  filter:=\"mag\" >= 6 AND \"time\" <= attribute(@parent, 'time'), order_by:=\"time\"))")
BANDS = "array_foreach(generate_series(1, 6), raster_value('slab2_depth', @element, $geometry))"
GAPS = "array_foreach(array_filter(" + BANDS + ", @element IS NOT NULL), abs(\"depth\" + @element))"
NEAREST = "array_min(" + GAPS + ")"
SLABS = ("array('Sumatra-Java', 'Sulawesi', 'Halmahera', 'Philippines', 'Cotabato', 'New Guinea')")
WHICH = ("with_variable('gaps', array_foreach(" + BANDS + ", abs(\"depth\" + @element)),\n"
         "with_variable('least', array_min(array_filter(@gaps, @element IS NOT NULL)),\n"
         "  CASE WHEN @least IS NOT NULL THEN " + SLABS + "[array_find(@gaps, @least)] END))")
IDS = {"2004 M9.1": "official20041226005853450_30", "Lombok M6.9": "us1000g3ub", "Lombok M6.4 foreshock": "us2000ggbs",
       "Pundong M6.3": "usp000ej1c", "deepest M6+": "iscgem17294667"}

app = QgsApplication([], False)
app.initQgis()


def values(layer, text, features=None, key="id"):
    context = QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(layer))
    e = QgsExpression(text)
    assert not e.hasParserError(), e.parserErrorString()
    e.prepare(context)
    out, t = {}, time.time()
    for f in features or layer.getFeatures():
        context.setFeature(f)
        v = e.evaluate(context)
        assert not e.hasEvalError(), (text, e.evalErrorString())
        out[f[key]] = v
    return out, time.time() - t


def main():
    eq = QgsVectorLayer((ROOT / "sample-data" / "earthquakes.csv").as_uri() + URI, "earthquakes", "delimitedtext")
    eq.setSubsetString('"longitude" >= 92')
    lb = QgsVectorLayer(str(ROOT / "sample-data" / "lombok_2018.geojson"), "lombok_2018", "ogr")
    slab = QgsRasterLayer(str(ROOT / "sample-data" / "slab2_depth.tif"), "slab2_depth")
    for layer in (eq, lb, slab):
        assert layer.isValid(), layer.name()
        QgsProject.instance().addMapLayer(layer)
    feats = {f["id"]: f for f in eq.getFeatures()}
    lbf = {f["id"]: f for f in lb.getFeatures()}
    print(f"--- 0. layers: earthquakes {eq.featureCount()}, lombok_2018 {lb.featureCount()}")
    print("   lombok_2018 fields:", ", ".join(f"{f.name()} ({f.typeName()})" for f in lb.fields()))
    print("   lombok_2018 geometry type:", lb.wkbType(), "| first event:", min(lbf.values(), key=lambda f: f["time"])["id"])
    m69 = lbf["us1000g3ub"]
    for text in ('"time"', 'datetime_from_epoch("time")', "format_date(datetime_from_epoch(\"time\"), 'yyyy-MM-dd HH:mm:ss t')",
                 "format_date(convert_timezone(datetime_from_epoch(\"time\"), timezone_from_id('Asia/Makassar')), 'yyyy-MM-dd HH:mm:ss t')",
                 "format_date(convert_timezone(datetime_from_epoch(\"time\"), timezone_from_id('UTC')), 'yyyy-MM-dd HH:mm:ss t')",
                 '"types"', "string_to_array(\"types\", ',')", "array_filter(string_to_array(\"types\", ','), @element <> '')",
                 "array_contains(string_to_array(\"types\", ','), 'shakemap')", "array_length(array_filter(string_to_array(\"ids\", ','), @element <> ''))",
                 '"ids"', 'z($geometry)', '"felt"', '"magType"', '"tz"'):
        print(f"   {text} on us1000g3ub:", values(lb, text, [m69])[0]["us1000g3ub"])
    shake, _ = values(lb, "array_contains(string_to_array(\"types\", ','), 'shakemap')")
    print("   events with 'shakemap' in types:", sum(bool(v) for v in shake.values()))
    nids, _ = values(lb, "array_length(array_filter(string_to_array(\"ids\", ','), @element <> ''))")
    print("   number of ids per event:", sorted(collections.Counter(nids.values()).items()))
    print("   in earthquakes too (same id):", sum(1 for k in lbf if k in feats), "| M4.5+ in lombok_2018:",
          sum(1 for f in lbf.values() if f["mag"] >= 4.5), "| M4.5+ in earthquakes inside the Lombok box and dates:",
          sum(1 for f in feats.values() if 115.5 <= f["longitude"] <= 117.2 and -9.2 <= f["latitude"] <= -7.8
              and dt.datetime(2018, 7, 1) <= f["time"].toPyDateTime().replace(tzinfo=None) < dt.datetime(2018, 10, 1)))
    print("   M6+ in lombok_2018:", [(f["id"], f["mag"], f["magType"], dt.datetime.fromtimestamp(f["time"] / 1000, dt.UTC).isoformat())
                                      for f in sorted(lbf.values(), key=lambda f: f["time"]) if f["mag"] >= 6])
    print("   magnitudes 5.5 to 6:", sorted(f["mag"] for f in lbf.values() if 5.5 <= f["mag"] < 6))

    print("--- 1. the main shock of each event:", MAIN)
    main_of, t = values(lb, MAIN)
    print(f"   {t:.2f} s; per main shock:", sorted(collections.Counter(main_of.values()).items(), key=lambda kv: str(kv[0])))
    print("   on us1000g3ub:", main_of["us1000g3ub"], "| on the first event:", main_of[min(lbf.values(), key=lambda f: f["time"])["id"]])
    print("   array before array_last on us1000g3ub:", values(lb, MAIN.replace("array_last(", "(", 1), [m69])[0])
    mains = sorted((f for f in lbf.values() if f["mag"] >= 6), key=lambda f: f["time"])
    hand = collections.Counter()
    for f in lbf.values():
        before = [m for m in mains if m["time"] <= f["time"]]
        hand[before[-1]["id"] if before else None] += 1
    print("   counted in Python:", sorted(hand.items(), key=lambda kv: str(kv[0])), "| same:", hand == collections.Counter(main_of.values()))
    wrong, _ = values(lb, MAIN.replace("attribute(@parent, 'time')", '"time"'))
    print('   with "time" <= "time" instead:', collections.Counter(wrong.values()))
    first, last = min(lbf.values(), key=lambda f: f["time"]), max(lbf.values(), key=lambda f: f["time"])
    print("   first event", first["id"], dt.datetime.fromtimestamp(first["time"] / 1000, dt.UTC), "| last", dt.datetime.fromtimestamp(last["time"] / 1000, dt.UTC))
    lb.addExpressionField(MAIN, QgsField("main", QMetaType.Type.QString))

    print("--- 2. relation main shocks.id <- lombok_2018.main")
    ms = QgsVectorLayer(str(ROOT / "sample-data" / "lombok_2018.geojson"), "main shocks", "ogr")
    ms.setSubsetString('"mag" >= 6')
    QgsProject.instance().addMapLayer(ms)
    print("   main shocks:", ms.featureCount())
    msf = {f["id"]: f for f in ms.getFeatures()}
    rel = QgsRelation()
    rel.setReferencingLayer(lb.id())
    rel.setReferencedLayer(ms.id())
    rel.addFieldPair("main", "id")
    rel.setId("main_shock")
    rel.setName("aftershocks")
    print("   valid:", rel.isValid(), rel.validationError())
    QgsProject.instance().relationManager().addRelation(rel)
    print("   relations:", [(r.id(), r.name()) for r in QgsProject.instance().relationManager().relations().values()])
    ids = [m["id"] for m in mains]
    for m in ids:
        print(f"   {m}: in earthquakes {m in feats}; getRelatedFeatures {len(list(rel.getRelatedFeatures(msf[m])))}")
    pick = [msf[m] for m in ids]
    for text in ("relation_aggregate('main_shock', 'count', \"id\")",
                 "relation_aggregate('main_shock', 'max', \"mag\")",
                 "relation_aggregate('main_shock', 'array_agg', \"mag\")",
                 "array_sort(relation_aggregate('main_shock', 'array_agg', \"mag\"), ascending:=false)",
                 "array_slice(array_sort(relation_aggregate('main_shock', 'array_agg', \"mag\"), ascending:=false), 0, 4)",
                 "array_length(array_filter(relation_aggregate('main_shock', 'array_agg', \"mag\"), @element >= 5))",
                 "array_foreach(relation_aggregate('main_shock', 'array_agg', \"time\", order_by:=\"time\"), (@element - \"time\") / 3600000)",
                 "array_length(array_filter(relation_aggregate('main_shock', 'array_agg', \"time\"), @element - \"time\" < 86400000))",
                 "array_length(array_filter(relation_aggregate('main_shock', 'array_agg', \"time\"), datetime_from_epoch(@element) - datetime_from_epoch(\"time\") < to_interval('1 day')))",
                 "array_max(relation_aggregate('main_shock', 'array_agg', \"time\")) - \"time\"",
                 "round((array_max(relation_aggregate('main_shock', 'array_agg', \"time\")) - \"time\") / 86400000, 1)",
                 "relation_aggregate('main_shock', 'concatenate', to_string(\"mag\"), concatenator:=', ', order_by:=\"time\")",
                 "array_to_string(array_foreach(array_slice(array_sort(relation_aggregate('main_shock', 'array_agg', \"mag\"), ascending:=false), 0, 4), format_number(@element, 1)), ', ')",
                 ):
        out, t = values(ms, text, pick)
        print(f"   {text} ({t:.2f} s):", out)
    e = QgsExpression("relation_aggregate('main_shock', 'count', \"id\", filter:=\"mag\" >= 5)")
    print("   relation_aggregate with filter:=, parser error:", e.hasParserError(), repr(e.parserErrorString()))
    t = time.time()
    n = sum(1 for _ in lb.getFeatures(QgsFeatureRequest().setFilterExpression("\"main\" = 'us1000g3ub'")))
    print(f"   one lookup of the children by the virtual field main: {n} in {time.time() - t:.2f} s")
    # by hand: per main shock, events within a day and >= M5
    for m in mains:
        kids = [f for f in lbf.values() if main_of[f["id"]] == m["id"]]
        mt = m["time"]
        print(f"   by hand {m['id']} M{m['mag']}: {len(kids)} events, M5+ {sum(f['mag'] >= 5 for f in kids)}, "
              f"within 1 day {sum((f['time'] - mt) < 86400000 for f in kids)}, last after {max((f['time'] - mt) for f in kids) / 86400000:.2f} days, "
              f"largest other {sorted((f['mag'] for f in kids), reverse=True)[:5]}")
        if m["id"] in feats:
            print(f"      earthquakes time {feats[m['id']]['time'].toString('yyyy-MM-dd HH:mm:ss.zzz t')} vs epoch {m['time']}")
    print("   main shocks that are not in earthquakes:", [m for m in ids if m not in feats])

    print("--- 3. all six slabs")
    one = values(eq, "raster_value('slab2_depth', 1, $geometry)")[0]
    print("   band 1 only: with a value", sum(v is not None for v in one.values()))
    arr, t = values(eq, BANDS)
    print(f"   {BANDS}: {t:.1f} s")
    for k in IDS:
        print(f"   {k}: {arr[IDS[k]]}")
    nb = collections.Counter(sum(v is not None for v in a) for a in arr.values())
    print("   number of slabs under each earthquake:", sorted(nb.items()))
    print("   with any slab:", sum(1 for a in arr.values() if any(v is not None for v in a)))
    gap, t = values(eq, NEAREST)
    print(f"   {NEAREST}: {t:.1f} s")
    for k in IDS:
        print(f"   {k}: {gap[IDS[k]]}")
    which, t = values(eq, WHICH)
    print(f"   {WHICH}: {t:.1f} s")
    for k in IDS:
        print(f"   {k}: {which[IDS[k]]!r}")
    print("   per slab:", collections.Counter(which.values()).most_common())
    cls = collections.Counter()
    for k, a in arr.items():
        f = feats[k]
        vals = [v for v in a if v is not None]
        if not vals or f["depth"] is None:
            cls[None] += 1
            continue
        g = min(abs(f["depth"] + v) for v in vals)
        assert abs(g - gap[k]) < 1e-9, (k, g, gap[k])
        # sign relative to nearest
        v = min(vals, key=lambda v: abs(f["depth"] + v))
        cls["at" if g <= 20 else ("above" if f["depth"] < -v else "below")] += 1
    print("   classes against the nearest slab (20 km):", cls.most_common())
    deep = [k for k, f in feats.items() if f["depth"] is not None and f["depth"] >= 300]
    deepcls = collections.Counter()
    for k in deep:
        vals = [v for v in arr[k] if v is not None]
        if vals:
            v = min(vals, key=lambda v: abs(feats[k]["depth"] + v))
            g = abs(feats[k]["depth"] + v)
            deepcls["at" if g <= 20 else ("above" if feats[k]["depth"] < -v else "below")] += 1
    print("   300 km or deeper:", len(deep), "with a slab:", sum(1 for k in deep if gap[k] is not None), "classes:", deepcls.most_common())
    print("   array_min(array_filter(...)) vs array_min with NULLs on the 2004 M9.1:",
          values(eq, "array_min(" + BANDS + ")", [feats[IDS['2004 M9.1']]])[0],
          values(eq, "array_min(array_filter(" + BANDS + ", @element IS NOT NULL))", [feats[IDS['2004 M9.1']]])[0])
    two = [k for k, a in arr.items() if sum(v is not None for v in a) >= 2]
    print("   with two or more slabs, per slab pair:", collections.Counter(tuple(i + 1 for i, v in enumerate(arr[k]) if v is not None) for k in two).most_common(6))
    ex = sorted(two, key=lambda k: -feats[k]["mag"])[:3]
    for k in ex:
        print(f"   example {k} M{feats[k]['mag']} {feats[k]['place']!r} depth {feats[k]['depth']}: {arr[k]} -> {which[k]!r}, gap {gap[k]}")
    print("   array_find on a NULL-padded array:", values(eq, "array_find(array(NULL, 3, 1), 1)", [feats[IDS['2004 M9.1']]])[0],
          "| array_min(array(NULL, 3, 1)):", values(eq, "array_min(array(NULL, 3, 1))", [feats[IDS['2004 M9.1']]])[0],
          "| abs(NULL):", values(eq, "abs(NULL)", [feats[IDS['2004 M9.1']]])[0])


main()
app.exitQgis()
