# Expressions in QGIS: Earthquakes in Indonesia

A tutorial by [OSGeo Indonesia](https://osgeo.id/): the expression language of QGIS, end to end, taught on one
dataset, the U.S. Geological Survey catalogue of the earthquakes around Indonesia since 1900. The reader ends with an
earthquake explorer, a QGIS project where every style, label, filter, form and page is an expression, and a
function of their own in Python. No plugins.
Bahasa Indonesia: [README.id.md](README.id.md).

**Read it at [osgeo.id/earthquake-expressions](https://osgeo.id/earthquake-expressions/)**, in English or Bahasa
Indonesia.

**The English edition is complete**: 15 chapters in four parts, 45 to 60 minutes each, about 13 hours in all. The
Indonesian edition is complete as well. Each chapter starts where the one before ends:

| Part | | Chapter | Bahasa Indonesia |
|---|---|---|---|
| I. The language | 1 | [The catalogue and the expression dialog](en/01-catalogue-and-expression-dialog.qmd) | [Katalog gempa dan dialog ekspresi](id/01-catalogue-and-expression-dialog.qmd) |
| | 2 | [Operators and conditions](en/02-operators-and-conditions.qmd) | [Operator dan kondisi](id/02-operators-and-conditions.qmd) |
| | 3 | [Text and numbers](en/03-text-and-numbers.qmd) | [Teks dan angka](id/03-text-and-numbers.qmd) |
| | 4 | [Dates and time zones](en/04-dates-and-time-zones.qmd) | [Tanggal dan zona waktu](id/04-dates-and-time-zones.qmd) |
| | 5 | [Selecting and filtering](en/05-selecting-and-filtering.qmd) | [Memilih dan menyaring](id/05-selecting-and-filtering.qmd) |
| II. Styling with expressions | 6 | [Data-defined styling](en/06-data-defined-styling.qmd) | [Gaya berbasis data](id/06-data-defined-styling.qmd) |
| | 7 | [Labels](en/07-labels.qmd) | [Label](id/07-labels.qmd) |
| | 8 | [Geometry generators](en/08-geometry-generators.qmd) | [Geometry generator](id/08-geometry-generators.qmd) |
| | 9 | [Time](en/09-time.qmd) | [Waktu](id/09-time.qmd) |
| III. Features that know each other | 10 | [Aggregates and overlays](en/10-aggregates-and-overlays.qmd) | [Agregat dan overlay](id/10-aggregates-and-overlays.qmd) |
| | 11 | [Relations and arrays](en/11-relations-and-arrays.qmd) | [Relasi dan array](id/11-relations-and-arrays.qmd) |
| | 12 | [Maps and variables](en/12-maps-and-variables.qmd) | [Map dan variabel](id/12-maps-and-variables.qmd) |
| IV. Expressions everywhere | 13 | [Forms, map tips and actions](en/13-forms-map-tips-and-actions.qmd) | [Formulir, map tip, dan action](id/13-forms-map-tips-and-actions.qmd) |
| | 14 | [Processing and the page](en/14-processing-and-the-page.qmd) | [Processing dan halaman peta](id/14-processing-and-the-page.qmd) |
| | 15 | [Your own functions and the earthquake explorer](en/15-functions-and-the-explorer.qmd) | [Fungsi sendiri dan penjelajah gempa](id/15-functions-and-the-explorer.qmd) |

The tutorial is written in English first; the Indonesian edition is translated from it, with the names of the QGIS
interface left in English as they appear in the pictures.

## Who it is for

Anyone who knows the QGIS window and wants to do more with it. No programming is needed; the last chapter introduces
a little Python. New to QGIS? Start with [QGIS Basics: Mapping a Kabupaten](https://osgeo.id/basic-atlas/).

## What it is, and is not

- **A course, not a hazard assessment.** The maps teach a method; they do not say where the next earthquake will
  strike, and they are not an official source.
- **One dataset, one product.** Every chapter works on the same catalogue and builds on the chapter before it.
- **Every chapter ends with a check**: a number the reader should get.
- **Every number has a source.** Every number in the text was measured by a script in QGIS 4.4.0, and every picture was
  taken by a script in a fresh QGIS profile.
- **No plugins.** Only what QGIS installs.

## Following the chapters

1. **Install [QGIS](https://qgis.org/) 4.4.** The chapters were made with QGIS 4.4.0 on Windows 11.
2. **Download this repository** (on GitHub: **Code > Download ZIP**). The data of the chapters is in `sample-data/`.
3. **Open the chapter pages** on the website, or the `.qmd` files in `en/`, and follow them in QGIS, in order: each
   chapter starts from the project `gempa.qgz` as the chapter before it saved it.
4. **Check each chapter's Checkpoint** before going on. If a number differs, the Troubleshooting table of the chapter
   lists the usual causes; otherwise, please open an issue.

## Where the numbers come from

Every number and fact in the chapters comes from a row of [`ledger.md`](ledger.md), published as the sources page of
the website. Each row says how a fact was measured, with which script and when, or where and when it was read. The
algorithms of the Processing Toolbox the tutorial uses, 4 of 785, are counted by `qgis/coverage.py` against the
series' master list `qgis/algorithms-qgis-4.4.tsv`, and published as the toolbox coverage page ([en/toolbox.qmd](en/toolbox.qmd)).

## Repository layout

| Path | What it holds |
|---|---|
| `en/`, `id/` | the chapters and the home pages, in English and Bahasa Indonesia |
| `tutorial.yml` | chapter titles, summaries, parts and order in both languages; menus and chapter tables are built from it |
| `ledger.md` | the source ledger |
| `sample-data/` | the data of the chapters and the scripts that made and measured them (`fetch_*.py`, `make_*.py`, `check_sample.py`) |
| `qgis/` | the scripts behind the numbers and pictures: `check_chNN.py` measures what a chapter states (run with the Python of QGIS); `shoot.py` starts QGIS with a clean profile and runs `shots_chNN.py` in it to take the screenshots; `functions/earthquakes.py` is the Python expression function of Chapter 15; `list_functions.py` lists every expression function of QGIS; `coverage.py` and `shots_coverage.py` count the algorithms of the Processing Toolbox and write `algorithms-qgis-4.4.tsv` |
| `figures/` | `hero.py`, which draws the image at the top of the home pages from `sample-data/`; `annotate.py`, which puts numbered marks on some screenshots of `figures/raw/` and writes them to `en/images/` and `id/images/` |
| `tools/` | the site tools (`site.py`, `prepare.py`, `check_site.py`, `check_size.py`), and `translations.py` |
| `.github/workflows/` | `publish.yml`, which renders the chapters and publishes the site |
| `_quarto.yml`, `index.qmd`, `assets/` | the website, in the structure and style of [osgeo.id](https://osgeo.id/) |

To build the website yourself: `python tools/site.py render` (Quarto 1.11 or later and Python with `pyyaml`; add
`--outside <folder>` when the repository sits in a cloud-synced folder), or `python tools/site.py preview` while
writing.

## Contributing

Corrections and translations are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). Questions and corrections:
[issues](https://github.com/osgeoid/earthquake-expressions/issues).

## Licence and citation

Code under the [Mozilla Public License 2.0](LICENSE); text and figures under [CC BY 4.0](LICENSE-CONTENT.md). The
data keep their own terms, listed on the home page and the sources page. To cite the tutorial, use
[CITATION.cff](CITATION.cff) ("Cite this repository" on GitHub).

Maintained by Benny Istanto for OSGeo Indonesia.
