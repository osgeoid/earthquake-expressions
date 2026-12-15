"""List every expression function of this QGIS, with its group, as a CSV: the base of the coverage page.

  python-qgis.bat qgis/list_functions.py OUT.csv

Runs without the QGIS window. Columns: name, group(s), whether it is a deprecated alias.
"""
import csv
import sys

from qgis.core import Qgis, QgsApplication, QgsExpression

app = QgsApplication([], False)
app.initQgis()
rows = []
for f in QgsExpression.Functions():
    rows.append((f.name(), ";".join(f.groups()), int(f.isDeprecated()), ";".join(f.aliases())))
rows.sort(key=lambda r: (r[1], r[0].lower()))
with open(sys.argv[1], "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["name", "groups", "deprecated", "aliases"])
    w.writerows(rows)
print(f"QGIS {Qgis.version()}: {len(rows)} functions")
app.exitQgis()
