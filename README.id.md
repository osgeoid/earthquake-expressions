# Ekspresi di QGIS: Gempa Bumi di Indonesia

Tutorial dari [OSGeo Indonesia](https://osgeo.id/): bahasa ekspresi QGIS dari awal sampai akhir, dipelajari dengan
satu dataset, yaitu katalog gempa U.S. Geological Survey di sekitar Indonesia sejak 1900. Di akhir tutorial pembaca
memiliki penjelajah gempa, proyek QGIS yang setiap gaya, label, filter, formulir, dan halamannya adalah ekspresi,
serta satu fungsi buatan sendiri dalam Python. Tanpa plugin. English: [README.md](README.md).

**Baca di [osgeo.id/earthquake-expressions](https://osgeo.id/earthquake-expressions/id/)**, dalam bahasa Inggris atau
bahasa Indonesia.

**Edisi bahasa Inggris sudah lengkap**: 15 bab dalam empat bagian, masing-masing 45 sampai 60 menit, sekitar 13 jam
seluruhnya. Edisi bahasa Indonesia juga sudah lengkap. Setiap bab dimulai dari akhir bab sebelumnya:

| Bagian | | Bab | English |
|---|---|---|---|
| I. Bahasanya | 1 | [Katalog gempa dan dialog ekspresi](id/01-catalogue-and-expression-dialog.qmd) | [The catalogue and the expression dialog](en/01-catalogue-and-expression-dialog.qmd) |
| | 2 | [Operator dan kondisi](id/02-operators-and-conditions.qmd) | [Operators and conditions](en/02-operators-and-conditions.qmd) |
| | 3 | [Teks dan angka](id/03-text-and-numbers.qmd) | [Text and numbers](en/03-text-and-numbers.qmd) |
| | 4 | [Tanggal dan zona waktu](id/04-dates-and-time-zones.qmd) | [Dates and time zones](en/04-dates-and-time-zones.qmd) |
| | 5 | [Memilih dan menyaring](id/05-selecting-and-filtering.qmd) | [Selecting and filtering](en/05-selecting-and-filtering.qmd) |
| II. Gaya dengan ekspresi | 6 | [Gaya berbasis data](id/06-data-defined-styling.qmd) | [Data-defined styling](en/06-data-defined-styling.qmd) |
| | 7 | [Label](id/07-labels.qmd) | [Labels](en/07-labels.qmd) |
| | 8 | [Geometry generator](id/08-geometry-generators.qmd) | [Geometry generators](en/08-geometry-generators.qmd) |
| | 9 | [Waktu](id/09-time.qmd) | [Time](en/09-time.qmd) |
| III. Fitur yang saling mengenal | 10 | [Agregat dan overlay](id/10-aggregates-and-overlays.qmd) | [Aggregates and overlays](en/10-aggregates-and-overlays.qmd) |
| | 11 | [Relasi dan array](id/11-relations-and-arrays.qmd) | [Relations and arrays](en/11-relations-and-arrays.qmd) |
| | 12 | [Map dan variabel](id/12-maps-and-variables.qmd) | [Maps and variables](en/12-maps-and-variables.qmd) |
| IV. Ekspresi di mana-mana | 13 | [Formulir, map tip, dan action](id/13-forms-map-tips-and-actions.qmd) | [Forms, map tips and actions](en/13-forms-map-tips-and-actions.qmd) |
| | 14 | [Processing dan halaman peta](id/14-processing-and-the-page.qmd) | [Processing and the page](en/14-processing-and-the-page.qmd) |
| | 15 | [Fungsi sendiri dan penjelajah gempa](id/15-functions-and-the-explorer.qmd) | [Your own functions and the earthquake explorer](en/15-functions-and-the-explorer.qmd) |

Tutorial ini ditulis dalam bahasa Inggris terlebih dahulu; edisi bahasa Indonesia diterjemahkan darinya, dengan nama
antarmuka QGIS tetap dalam bahasa Inggris seperti yang tampak di gambar.

## Untuk siapa

Siapa saja yang sudah mengenal jendela QGIS dan ingin berbuat lebih banyak dengannya. Tidak perlu bisa memprogram;
bab terakhir memperkenalkan sedikit Python. Baru mengenal QGIS? Mulailah dengan
[Dasar QGIS: Memetakan Kabupaten](https://osgeo.id/basic-atlas/id/).

## Cakupan dan batasan

- **Kursus, bukan kajian bahaya.** Peta-petanya mengajarkan sebuah metode; peta itu tidak menunjukkan di mana gempa
  berikutnya akan terjadi, dan bukan sumber resmi.
- **Satu dataset, satu produk.** Setiap bab memakai katalog yang sama dan melanjutkan bab sebelumnya.
- **Setiap bab diakhiri pemeriksaan**: sebuah angka yang seharusnya didapat pembaca.
- **Setiap angka ada sumbernya.** Setiap angka dalam teks diukur dengan skrip di QGIS 4.4.0, dan setiap gambar diambil
  dengan skrip di profil QGIS yang baru.
- **Tanpa plugin.** Hanya yang dipasang oleh QGIS.

## Mengikuti bab

1. **Pasang [QGIS](https://qgis.org/) 4.4.** Bab-bab dibuat dengan QGIS 4.4.0 di Windows 11.
2. **Unduh repositori ini** (di GitHub: **Code > Download ZIP**). Data untuk bab-bab ada di `sample-data/`.
3. **Buka halaman bab** di situs web, atau file `.qmd` di `id/` atau `en/`, dan ikuti di QGIS secara berurutan: setiap bab
   dimulai dari proyek `gempa.qgz` seperti yang disimpan bab sebelumnya.
4. **Periksa Checkpoint setiap bab** sebelum lanjut. Jika angkanya berbeda, tabel Pemecahan masalah di bab itu memuat
   penyebab yang umum; jika tidak membantu, silakan buka issue.

## Asal angka

Setiap angka dan fakta dalam bab berasal dari satu baris di [`ledger.md`](ledger.md), yang diterbitkan sebagai
halaman sumber di situs web. Algoritme Processing Toolbox yang dipakai tutorial ini, 4 dari 785, dihitung oleh
`qgis/coverage.py` terhadap daftar induk seri `qgis/algorithms-qgis-4.4.tsv`, dan diterbitkan sebagai halaman cakupan
toolbox ([id/toolbox.qmd](id/toolbox.qmd)).

## Susunan repositori

| Path | Isinya |
|---|---|
| `en/`, `id/` | bab-bab dan halaman beranda, dalam bahasa Inggris dan bahasa Indonesia |
| `tutorial.yml` | judul, ringkasan, bagian, dan urutan bab dalam kedua bahasa; menu dan tabel bab dibangun darinya |
| `ledger.md` | ledger sumber |
| `sample-data/` | data untuk bab-bab dan skrip yang membuat serta mengukurnya (`fetch_*.py`, `make_*.py`, `check_sample.py`) |
| `qgis/` | skrip di balik angka dan gambar: `check_chNN.py` mengukur apa yang dinyatakan sebuah bab (dijalankan dengan Python bawaan QGIS); `shoot.py` menjalankan QGIS dengan profil bersih dan menjalankan `shots_chNN.py` di dalamnya untuk mengambil tangkapan layar; `functions/earthquakes.py` adalah fungsi ekspresi Python dari Bab 15; `list_functions.py` mendaftar semua fungsi ekspresi QGIS; `coverage.py` dan `shots_coverage.py` menghitung algoritme Processing Toolbox dan menulis `algorithms-qgis-4.4.tsv` |
| `figures/` | `hero.py`, yang menggambar gambar di bagian atas halaman beranda dari `sample-data/`; `annotate.py`, yang memberi tanda bernomor pada sebagian tangkapan layar di `figures/raw/` dan menuliskannya ke `en/images/` dan `id/images/` |
| `tools/` | alat situs web (`site.py`, `prepare.py`, `check_site.py`, `check_size.py`), dan `translations.py` |
| `.github/workflows/` | `publish.yml`, yang merender bab-bab dan menerbitkan situs |
| `_quarto.yml`, `index.qmd`, `assets/` | situs web, dengan struktur dan gaya [osgeo.id](https://osgeo.id/) |

Untuk membangun situs sendiri: `python tools/site.py render` (Quarto 1.11 atau lebih baru dan Python dengan `pyyaml`;
tambahkan `--outside <folder>` jika repositori berada di folder yang disinkronkan ke cloud), atau
`python tools/site.py preview` saat menulis.

## Berkontribusi

Koreksi dan terjemahan dipersilakan: lihat [CONTRIBUTING.id.md](CONTRIBUTING.id.md). Pertanyaan dan koreksi:
[issues](https://github.com/osgeoid/earthquake-expressions/issues).

## Lisensi dan sitasi

Kode berlisensi [Mozilla Public License 2.0](LICENSE); teks dan gambar berlisensi [CC BY 4.0](LICENSE-CONTENT.md).
Data mengikuti ketentuannya masing-masing, yang tercantum di halaman beranda dan halaman sumber. Untuk mengutip
tutorial ini, gunakan [CITATION.cff](CITATION.cff) ("Cite this repository" di GitHub).

Dikelola oleh Benny Istanto untuk OSGeo Indonesia.
