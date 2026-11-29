# Rencana kerja: grafik bergaya Astryx (Vega + Vega-Lite, tanpa React)

Status: disetujui pemilik produk 29 Nov 2026 (dependensi Vega diizinkan; radar dipertahankan).
Ditulis untuk dikerjakan model/engineer lain **persis berurutan**. Jangan improvisasi di luar dokumen ini;
bila ada yang tidak cocok dengan kode, berhenti dan laporkan.

## 0. Tujuan dan batasan

Tujuan: semua grafik di aplikasi tampil seperti grafik Astryx (`@astryxdesign/vega`), dengan tooltip,
mode gelap, dan format angka Indonesia, di halaman Jinja yang sudah ada.

Dasar: `@astryxdesign/vega` hanya pembungkus React di atas Vega-Lite. Gayanya ada di satu objek
konfigurasi (`buildVegaLiteConfig` di repo `meta/astryx`, berkas `packages/vega/src/vegaLiteConfig.ts`).
Kita menyalin konfigurasi itu ke JS biasa.

BOLEH: menyalin berkas statis Vega ke `static/vendor/`, menambah JS/CSS/Python/template sesuai rencana ini.
JANGAN:
- memakai CDN (semua berkas disimpan di repo);
- memasang Node/npm di server atau menambah build step; React; dependensi Python baru;
- mengubah rute, logika impor, analisis, MCP, atau skema database;
- menghapus tabel angka (tabel adalah cadangan bila JS gagal, dan dibaca pembaca layar);
- menulis warna hex di CSS/JS/Python. Warna hanya lewat token (lihat §3).

## 1. Peta grafik (yang diganti)

| # | Halaman | Template | Sumber data sekarang | Grafik baru |
|---|---|---|---|---|
| G1 | Laporan › Gambaran tim | `templates/reports.html` | `repository.report_overview()["radar"]` | Radar (Vega) |
| G2 | Laporan › Pola penilaian | `templates/patterns.html` | `repository.org_patterns()["radar"]` | Radar (Vega), sama dengan G1 |
| G3 | Laporan › Gambaran tim | `reports.html` | `report_overview()["trend_chart"]` | Garis tren (Vega-Lite) |
| G4 | Laporan › Pola penilaian | `patterns.html` | `org_patterns()["trend_chart"]` | Garis tren, sama dengan G3 |
| G5 | Rencana › Ringkasan tim | `templates/plans.html` | `repository.monitoring()["chart"]` | Garis tren |
| G6 | Karyawan › Riwayat | `templates/history.html` | `repository.person_history()["chart"]` | Garis tren + garis standar |
| G7 | Laporan › Gambaran tim | `reports.html` | `report_overview()["bands"]` (donut) | Batang horizontal sebaran (Vega-Lite) |
| G8 | Laporan › Pola penilaian | `patterns.html` | `org_patterns()["sentiment"]` (tabel) | Batang bertumpuk 100% per peran (Vega-Lite), tabel tetap |
| G9 | Rencana › Rencana tim | `templates/team_plan.html` | `repository.team_plan()["monthly"]` (tabel) | Area kumulatif + garis 100% (Vega-Lite), tabel tetap |
| G10 | Profil karyawan | `templates/person.html` | `person_detail()["profile"]["rows"]` | Bullet chart kecil per indikator (Vega-Lite) di kolom Nilai |

Tidak ada tes yang bergantung pada partial SVG lama (`partials/line_chart.svg.html`, `radar.svg.html`,
`donut.svg.html`) atau fungsi `app/services/charts.py`. Keduanya dihapus di langkah terakhir (§7.9).

## 2. Langkah 1: salin pustaka Vega (versi dikunci)

Versi (dicek 29 Nov 2026, lisensi BSD-3-Clause semua): `vega@6.4.0`, `vega-lite@6.5.0`, `vega-embed@7.4.0`.

```bash
mkdir -p static/vendor/vega && cd "$(mktemp -d)"
npm pack vega@6.4.0 vega-lite@6.5.0 vega-embed@7.4.0
for f in *.tgz; do mkdir -p "${f%.tgz}" && tar xzf "$f" -C "${f%.tgz}"; done
cp vega-6.4.0/package/build/vega.min.js              <repo>/static/vendor/vega/
cp vega-lite-6.5.0/package/build/vega-lite.min.js    <repo>/static/vendor/vega/
cp vega-embed-7.4.0/package/build/vega-embed.min.js  <repo>/static/vendor/vega/
cp vega-6.4.0/package/LICENSE <repo>/static/vendor/vega/LICENSE-vega
cp vega-lite-6.5.0/package/LICENSE <repo>/static/vendor/vega/LICENSE-vega-lite
cp vega-embed-7.4.0/package/LICENSE <repo>/static/vendor/vega/LICENSE-vega-embed
```

Ukuran kira-kira: vega 521 KB, vega-lite 258 KB, vega-embed 61 KB. Ketiganya UMD dan membuat global
`vega`, `vegaLite`, `vegaEmbed`. Urutan muat wajib: vega → vega-lite → vega-embed.

Tulis `static/vendor/vega/README.md`: nama paket, versi, lisensi, tanggal, perintah di atas.

Cek: `ls -la static/vendor/vega` menampilkan 3 berkas `.min.js` + 3 LICENSE + README.

## 3. Langkah 2: token warna data Astryx

Token data (`--color-data-*`) **tidak ada** di `static/astryx/theme.css` kita. Token itu ada di
`@astryxdesign/core@0.7.17` berkas `dist/astryx.css` (56 token: `categorical-*` ×10, `neutral`,
dan gradasi `blue|gray|orange|pink|purple|red|shamrock|teal|yellow`-1..5).

```bash
cd "$(mktemp -d)" && npm pack @astryxdesign/core@0.7.17 && tar xzf astryx*-core-0.7.17.tgz
grep -o -- '--color-data-[a-z0-9-]*:light-dark([^)]*)' package/dist/astryx.css | sort -u
```

Buat `static/astryx/data-tokens.css` berisi persis hasil perintah itu dalam satu blok:

```css
/* Token data-viz Astryx (disalin dari @astryxdesign/core@0.7.17 dist/astryx.css). Jangan diedit manual. */
[data-astryx-theme="neutral"] {
  --color-data-blue-1: light-dark(#DBECFF, #DBECFF);
  /* ... 56 baris, apa adanya ... */
}
```

Tambahkan `<link rel="stylesheet" href="/static/astryx/data-tokens.css">` di `templates/base.html` dan
`templates/report_print.html`, tepat setelah `theme.css`.

Cek: di peramban, `getComputedStyle(document.documentElement).getPropertyValue('--color-data-categorical-blue')` tidak kosong.

## 4. Langkah 3: `static/charts.js` (tema + perender)

Satu berkas JS biasa (IIFE, tanpa modul). Isinya:

### 4.1 Pembaca token (PENTING: jangan pakai getPropertyValue untuk warna)

Nilai token berbentuk `light-dark(#a, #b)`. `getPropertyValue` mengembalikan teks itu mentah dan Vega
tidak bisa membacanya. Untuk warna, resolusikan lewat elemen penguji:

```js
var probe;
function color(name) {           // name = "--color-..."
  if (!probe) { probe = document.createElement("span"); probe.style.display = "none"; document.body.appendChild(probe); }
  probe.style.color = "var(" + name + ")";
  return getComputedStyle(probe).color;      // "rgb(...)" sesuai mode terang/gelap saat ini
}
function raw(name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); } // untuk font
```

### 4.2 Pengganti placeholder

Spec dari Python memakai string `"token:--color-..."` atau `"font:--font-family-body"`. Sebelum render,
telusuri spec secara rekursif dan ganti: `token:X` → `color(X)`, `font:X` → `raw(X)`.

### 4.3 Konfigurasi Astryx (salinan `buildVegaLiteConfig`)

Fungsi `astryxConfig()` mengembalikan objek ini (nilai disalin dari Astryx; `token()` = `color()`,
font = `raw()`):

```js
{
  axis: { domainColor: token('--color-icon-primary'), domainWidth: 0.5, gridColor: token('--color-background-muted'),
          labelColor: token('--color-text-secondary'), labelFont: raw('--font-family-body'), labelFontSize: 12,
          labelLineHeight: 16, labelPadding: 8, tickCount: 5, ticks: false, title: null },
  axisX: { grid: false }, axisXQuantitative: { domain: true }, axisY: { domain: false },
  axisYQuantitative: { grid: true, gridWidth: 0.5 },
  background: token('--color-background-card'),
  legend: { labelColor: token('--color-text-secondary'), labelFont: raw('--font-family-body'), labelFontSize: 12,
            labelPadding: 8, offset: 16, orient: 'bottom', rowPadding: 12, title: null },   // 'bottom' (bukan 'right') agar muat di ponsel
  line: { strokeCap: 'round', strokeJoin: 'round', strokeWidth: 2 },
  padding: 16,
  point: { shape: 'circle', size: 64, filled: true, fill: token('--color-background-card') },
  range: {
    category: ['blue','orange','purple','green','pink','cyan','red','teal','brown','indigo']
                .map(function (h) { return token('--color-data-categorical-' + h); }),
    ordinal: [5,4,3,2,1].map(function (i) { return token('--color-data-blue-' + i); }),
    ramp: [1,2,3,4,5].map(function (i) { return token('--color-data-blue-' + i); })
  },
  scale: { bandPaddingInner: 0.1 },
  text: { color: token('--color-text-primary'), font: raw('--font-family-body') },
  title: { anchor: 'start', color: token('--color-text-primary'), font: raw('--font-family-heading'), offset: 16 },
  view: { stroke: null },
  locale: { number: { decimal: ',', thousands: '.', grouping: [3], currency: ['Rp', ''] } }
}
```

Catatan: `locale` diberikan lewat opsi `vegaEmbed(el, spec, { config, formatLocale: {...} })`, bukan
di config, bila versi vega-embed menolak kunci `locale` di config. Cek di peramban: angka tooltip harus `3,5`.

### 4.4 Render

```js
function renderAll() {
  document.querySelectorAll("[data-chart]").forEach(function (el) {
    var spec = resolve(JSON.parse(el.getAttribute("data-chart")));
    vegaEmbed(el, spec, { actions: false, renderer: "svg", config: astryxConfig(),
                          formatLocale: { decimal: ",", thousands: ".", grouping: [3], currency: ["Rp", ""] },
                          tooltip: { theme: "custom" } })
      .then(function () { el.closest("figure").classList.add("is-ready"); })
      .catch(function (e) { console.error("grafik gagal", e); });   // tabel cadangan tetap tampil
  });
}
```

- Jalankan `renderAll()` saat `DOMContentLoaded`.
- Render ulang saat mode berubah: di `static/app.js`, setelah tombol `[data-theme-toggle]` mengganti tema,
  kirim `document.dispatchEvent(new Event("kk:theme"))`; di `charts.js` dengarkan `kk:theme` dan
  `matchMedia('(prefers-color-scheme: dark)').addEventListener('change', ...)` lalu `renderAll()`.
- Lebar responsif: semua spec Vega-Lite memakai `"width": "container"`, `"autosize": {"type": "fit", "contains": "padding"}`.
  Radar (Vega) memakai lebar tetap 360 dan diskalakan dengan CSS (`max-width: 100%`).

### 4.5 Gaya tooltip (CSS di `static/app.css`)

```css
#vg-tooltip-element.vg-tooltip.custom-theme { background: var(--color-background-popover, var(--color-background-card));
  color: var(--color-text-primary); border: 1px solid var(--color-border); border-radius: var(--radius-element, 8px);
  box-shadow: var(--shadow-med); font-family: var(--font-family-body); font-size: var(--text-supporting-size, 0.85rem); }
.chart-figure { margin: 0; }
.chart-figure [data-chart] { width: 100%; min-height: 220px; }
.chart-figure .vega-embed { width: 100%; }
.chart-figure figcaption { color: var(--color-text-secondary); font-size: var(--text-supporting-size, 0.85rem); margin-top: var(--sp-2); }
```

## 5. Langkah 4: pembuat spec di Python (`app/services/vega.py`)

Modul baru, fungsi murni (tanpa DB), mengembalikan `dict` spec. Semua label periode lewat
`app.copy.period_label`. Semua warna dengan placeholder `"token:--color-..."`.

### 5.1 `trend_line(series, *, target=None, scale=None, title=None) -> dict` (G3–G6)

Input `series`: format lama `[{label, points: [(periode, nilai|None), ...]}]` (sama dengan input
`charts.line_chart`). Ubah ke baris data `{"periode": period_label(p), "urut": i, "indikator": label, "nilai": v}`
(lewati `None`). Spec Vega-Lite:

```python
{
  "$schema": "https://vega.github.io/schema/vega-lite/v6.json",
  "width": "container", "height": 260, "autosize": {"type": "fit", "contains": "padding"},
  "data": {"values": rows},
  "layer": [
    {"mark": {"type": "line", "point": True},
     "encoding": {
       "x": {"field": "periode", "type": "ordinal", "sort": {"field": "urut"}, "axis": {"labelAngle": 0}},
       "y": {"field": "nilai", "type": "quantitative", "scale": {"domain": [lo, hi]}},
       "color": {"field": "indikator", "type": "nominal"},
       "strokeDash": {"field": "indikator", "type": "nominal"},          # pola garis berbeda, bukan hanya warna
       "tooltip": [{"field": "indikator", "title": "Indikator"}, {"field": "periode", "title": "Periode"},
                   {"field": "nilai", "title": "Nilai", "format": ".1f"}]}},
  ]
}
```

- `lo, hi`: dari `scale=(min, max)` bila diberikan; kalau tidak, `0` dan `5` (naikkan ke 10 atau 100 bila
  nilai terbesar melebihi; sama dengan logika `charts.line_chart`).
- Bila `target` (angka) diberikan, tambahkan layer garis standar:
  `{"mark": {"type": "rule", "strokeDash": [4, 4], "color": "token:--color-text-secondary"}, "encoding": {"y": {"datum": target}}}`
  dan layer teks `"Standar"` di ujung kanan. Hanya dipakai di G6 bila semua indikator orang itu punya
  standar yang sama; kalau berbeda, jangan gambar garis standar.
- Bila hanya ada 1 periode: kembalikan spec titik saja (mark `point`), bukan garis.

### 5.2 `radar(table, cycles, *, scale_max=5.0) -> dict` (G1, G2)

Input: `table` = `org_averages()["table"]` (tiap baris `{indicator, points: [(periode, nilai)], scale_max}`),
`cycles` = label periode. Nilai disetarakan ke 0–5 seperti sekarang: `v / row["scale_max"] * 5`.
Baris data: `{"key": indikator, "value": nilai_setara, "asli": nilai_asli, "category": period_label(periode)}`.

Spec **Vega** (bukan Vega-Lite; diadaptasi dari contoh resmi Vega "Radar Chart"):

```python
{
  "$schema": "https://vega.github.io/schema/vega/v6.json",
  "width": 360, "height": 360, "padding": 56,
  "autosize": {"type": "none", "contains": "padding"},
  "signals": [{"name": "radius", "update": "width / 2"}],
  "data": [
    {"name": "table", "values": rows},
    {"name": "keys", "source": "table", "transform": [{"type": "aggregate", "groupby": ["key"]}]},
    {"name": "levels", "values": [{"v": 1}, {"v": 2}, {"v": 3}, {"v": 4}, {"v": 5}]}
  ],
  "scales": [
    {"name": "angular", "type": "point", "range": {"signal": "[-PI, PI]"}, "padding": 0.5,
     "domain": {"data": "table", "field": "key"}},
    {"name": "radial", "type": "linear", "range": {"signal": "[0, radius]"}, "zero": True, "nice": False,
     "domain": [0, 5]},
    {"name": "color", "type": "ordinal", "domain": {"data": "table", "field": "category"},
     "range": ["token:--color-data-categorical-blue", "token:--color-data-categorical-orange",
               "token:--color-data-categorical-purple", "token:--color-data-categorical-green"]}
  ],
  "encode": {"enter": {"x": {"signal": "radius"}, "y": {"signal": "radius"}}},
  "legends": [{"fill": "color", "orient": "bottom", "direction": "horizontal",
               "labelColor": "token:--color-text-secondary", "labelFont": "font:--font-family-body"}],
  "marks": [
    {"type": "symbol", "from": {"data": "levels"}, "zindex": 0,
     "encode": {"enter": {"x": {"value": 0}, "y": {"value": 0}, "shape": {"value": "circle"},
       "size": {"signal": "pow(2 * scale('radial', datum.v), 2)"},
       "fill": {"value": "transparent"}, "stroke": {"value": "token:--color-border"}, "strokeWidth": {"value": 1}}}},
    {"type": "rule", "name": "radial-grid", "from": {"data": "keys"}, "zindex": 0,
     "encode": {"enter": {"x": {"value": 0}, "y": {"value": 0},
       "x2": {"signal": "radius * cos(scale('angular', datum.key))"},
       "y2": {"signal": "radius * sin(scale('angular', datum.key))"},
       "stroke": {"value": "token:--color-border"}, "strokeWidth": {"value": 1}}}},
    {"type": "group", "name": "categories", "zindex": 1,
     "from": {"facet": {"data": "table", "name": "facet", "groupby": ["category"]}},
     "marks": [
       {"type": "line", "from": {"data": "facet"},
        "encode": {"enter": {"interpolate": {"value": "linear-closed"},
          "x": {"signal": "scale('radial', datum.value) * cos(scale('angular', datum.key))"},
          "y": {"signal": "scale('radial', datum.value) * sin(scale('angular', datum.key))"},
          "stroke": {"scale": "color", "field": "category"}, "strokeWidth": {"value": 2},
          "fill": {"scale": "color", "field": "category"}, "fillOpacity": {"value": 0.12}}}},
       {"type": "symbol", "from": {"data": "facet"},
        "encode": {"enter": {
          "x": {"signal": "scale('radial', datum.value) * cos(scale('angular', datum.key))"},
          "y": {"signal": "scale('radial', datum.value) * sin(scale('angular', datum.key))"},
          "size": {"value": 48}, "fill": {"scale": "color", "field": "category"},
          "stroke": {"value": "token:--color-background-card"}, "strokeWidth": {"value": 1.5},
          "tooltip": {"signal": "{'Periode': datum.category, 'Indikator': datum.key, 'Nilai': format(datum.asli, '.1f')}"}}}}
     ]},
    {"type": "text", "from": {"data": "keys"}, "zindex": 2,
     "encode": {"enter": {
       "x": {"signal": "(radius + 10) * cos(scale('angular', datum.key))"},
       "y": {"signal": "(radius + 10) * sin(scale('angular', datum.key))"},
       "text": {"field": "key"},
       "align": [{"test": "abs(scale('angular', datum.key)) > PI / 2", "value": "right"}, {"value": "left"}],
       "baseline": [{"test": "scale('angular', datum.key) > 0", "value": "top"},
                    {"test": "scale('angular', datum.key) == 0", "value": "middle"}, {"value": "bottom"}],
       "fill": {"value": "token:--color-text-primary"}, "font": {"value": "font:--font-family-body"},
       "fontSize": {"value": 12}, "limit": {"value": 120}}}}
  ]
}
```

Bila kurang dari 3 indikator, radar tidak bermakna: kembalikan `trend_line` sebagai gantinya.
Caption di template: "Nilai disetarakan ke skala 1–5 agar indikator dengan skala berbeda bisa dibandingkan."

### 5.3 `distribution(bands) -> dict` (G7)

Input `report_overview()["bands"]` (dict urut, 5 pita). Vega-Lite batang horizontal:
y = pita (urutan tetap, `sort: None`), x = jumlah orang, warna tetap per pita lewat
`"scale": {"domain": [5 label pita], "range": ["token:--color-data-red-3", "token:--color-data-orange-3",
"token:--color-data-yellow-3", "token:--color-data-teal-3", "token:--color-data-shamrock-3"]}`,
`"legend": None`, layer teks jumlah di ujung batang, tooltip `{pita, jumlah}`. Tinggi 200.

### 5.4 `stacked_share(sentiment) -> dict` (G8)

Input `org_patterns()["sentiment"]` = `{peran: {"positif": n, "netral": n, "perlu perhatian": n}}`.
Baris `{peran: label Indonesia (atasan/rekan/diri sendiri/bawahan), nada, jumlah}`. Batang horizontal
`stack: "normalize"`, x format `.0%`, warna `positif → token:--color-data-shamrock-3`,
`netral → token:--color-data-gray-3`, `perlu perhatian → token:--color-data-orange-3`, legenda bawah.

### 5.5 `cumulative(monthly) -> dict` (G9)

Input `team_plan()["monthly"]` (`{label, done, total, percent}`). Vega-Lite area + garis, x = bulan
(ordinal, urutan input), y = `percent` 0–100 dengan sumbu `format: "d"` dan label "%", rule di y=100
putus-putus `token:--color-text-secondary`. Persen `None` dilewati.

### 5.6 `bullet(value, target, lo, hi) -> dict` (G10)

Grafik mini untuk satu indikator (lebar 160, tinggi 28, tanpa sumbu, tanpa padding besar):
- latar: rect dari `lo` ke `hi` warna `token:--color-background-muted`;
- batang nilai: dari `lo` ke `value`, warna `token:--color-data-blue-3`; bila `value < target`,
  warna `token:--color-data-orange-3`;
- tick standar di `target`, warna `token:--color-text-primary`, tebal 2 (lewati bila `target` None);
- tooltip `Nilai`, `Standar`.
Bila `value` None (penilai berselisih), jangan buat grafik (template tetap menampilkan lencana "Penilai berbeda pendapat").

### 5.7 Tes Python wajib (`tests/test_vega_specs.py`)

Untuk tiap fungsi: (a) `$schema` benar (vega/v6 untuk radar, vega-lite/v6 lainnya), (b) data berisi label
periode ramah (tidak ada regex `\b20\d\d-[HQ][1-4]\b` di `json.dumps(spec)`), (c) tidak ada `#` hex di
`json.dumps(spec)`, (d) kasus tepi: data kosong, satu periode, nilai `None`, indikator < 3 untuk radar.

## 6. Langkah 5: template

### 6.1 Partial `templates/partials/chart.html`

```jinja
{# chart(spec, caption, table_html=None) #}
{% macro chart(spec, label, caption=None) -%}
<figure class="chart-figure" aria-label="{{ label }}">
  <div data-chart='{{ spec|tojson|forceescape }}' role="img" aria-label="{{ label }}"></div>
  {% if caption %}<figcaption>{{ caption }}</figcaption>{% endif %}
  {% if caller %}<details class="small"><summary>Lihat data</summary>{{ caller() }}</details>{% endif %}
</figure>
{%- endmacro %}
```

Penting: atribut memakai kutip tunggal, jadi isi JSON wajib di-escape (`forceescape` mengubah `'` jadi `&#39;`).
Cek di tes: `json.loads(html.unescape(attr))` berhasil.

### 6.2 Skrip hanya di halaman bergrafik

Tambahkan `{% block scripts %}{% endblock %}` di `templates/base.html` sebelum `</body>`, dan partial
`templates/partials/chart_scripts.html`:

```html
<script src="/static/vendor/vega/vega.min.js" defer></script>
<script src="/static/vendor/vega/vega-lite.min.js" defer></script>
<script src="/static/vendor/vega/vega-embed.min.js" defer></script>
<script src="/static/charts.js" defer></script>
```

Halaman G1–G10 menambah `{% block scripts %}{% include "partials/chart_scripts.html" %}{% endblock %}`.

### 6.3 Penggantian per halaman

Data spec dihitung di repository (tambahkan kunci baru, jangan hapus kunci lama sampai §7.9):

| Fungsi repository | Kunci baru |
|---|---|
| `report_overview()` | `radar_spec = vega.radar(avgs["table"], avgs["cycles"])`, `trend_spec = vega.trend_line(avgs["series"])`, `bands_spec = vega.distribution(bands)` |
| `org_patterns()` | `radar_spec`, `trend_spec` (sama), `sentiment_spec = vega.stacked_share(sentiment)` |
| `monitoring()` | `trend_spec = vega.trend_line(avgs["series"])` |
| `person_history()` | `trend_spec = vega.trend_line(series, target=<standar bila seragam>, scale=<skala bila seragam>)` |
| `team_plan()` | `monthly_spec = vega.cumulative(monthly)` |
| `person_profile()` | tiap baris: `row["bullet_spec"] = vega.bullet(agreed, target, lo, hi)` |

Di template, ganti `{% include "partials/radar.svg.html" %}` dsb. dengan
`{% call chart(radar_spec, "Nilai rata-rata tiap kompetensi per periode", "Nilai disetarakan ke skala 1–5 ...") %}<tabel angka>{% endcall %}`.
Tabel angka cadangan: indikator × periode (pakai `trend_table`/`table` yang sudah ada, format `|num`, periode `|period`).

Di `person.html`, kolom Nilai: tampilkan `{{ chart(r.bullet_spec, "Nilai " ~ r.indicator ~ " dibanding standar") }}`
di bawah angka, hanya bila `r.bullet_spec`.

## 7. Urutan kerja dan commit (satu commit per butir)

1. Vendor Vega + README lisensi (§2). Commit `Vendor: Vega 6.4.0, Vega-Lite 6.5.0, vega-embed 7.4.0`.
2. Token data (§3). Commit.
3. `static/charts.js` + CSS tooltip + event `kk:theme` di `app.js` (§4). Commit.
4. `app/services/vega.py` + `tests/test_vega_specs.py` (§5). `pytest -q tests/test_vega_specs.py` hijau. Commit.
5. Partial `chart.html`, `chart_scripts.html`, block `scripts` di base (§6.1–6.2). Commit.
6. G1, G3, G7 di `reports.html`. Cek visual (§8). Commit.
7. G2, G4, G8 di `patterns.html`; G5 di `plans.html`; G6 di `history.html`; G9 di `team_plan.html`. Commit.
8. G10 di `person.html`. Commit.
9. Bersih-bersih: hapus `partials/line_chart.svg.html`, `radar.svg.html`, `donut.svg.html`; hapus kunci
   lama (`radar`, `trend_chart`, `chart`, `donut`) dari repository; hapus `app/services/charts.py`
   bila tidak ada lagi yang memakainya (cek `grep -rn "charts\." app`); hapus CSS `.chart-line`, `.radar-*`,
   `.donut*`, `.series-*` yang tidak terpakai. `report_print.html` (cetak) memakai tabel saja, tanpa grafik. Commit.
10. ADR `docs/adr/0007-vega-charts.md` (keputusan, versi, alasan, cara update versi) + baris di README. Commit.

## 8. Verifikasi (wajib sebelum push)

```bash
ruff check .
python -m pytest -q                         # semua hijau; tes memakai DB *_test otomatis
make reset-demo && uvicorn app.main:app --port 8000 &   # DB lokal, BUKAN DB produksi
BASE_URL=http://127.0.0.1:8000 bash scripts/smoke.sh
```

Cek visual dengan Playwright (Chromium sudah terpasang; jangan `playwright install`). Skrip Node di folder
scratch: login `hr@kerjakita.local` / `kerjakita-demo`, buka `/reports`, `/reports/patterns`, `/plans`,
`/plans/team`, `/employees/1`, `/employees/1/history`, pada lebar 1280 dan 390, mode terang dan gelap
(`colorScheme: 'dark'`), lalu pastikan:
- setiap `figure.chart-figure` punya kelas `is-ready` dan berisi `<svg>`;
- `page.on('console')` tidak mencatat error;
- `document.documentElement.scrollWidth <= clientWidth` (tanpa gulir samping);
- hover satu titik garis memunculkan tooltip berisi angka dengan koma (mis. `3,5`).
Simpan tangkapan layar dan lihat sendiri: warna mengikuti mode, label tidak terpotong, radar terbaca.

## 9. Kriteria selesai

- 10 grafik di §1 tampil bergaya Astryx, ada tooltip, ikut mode gelap, angka berkoma.
- Tanpa JS, setiap grafik tetap punya tabel "Lihat data".
- `pytest` hijau, `ruff` bersih, `smoke.sh` ok, cek Playwright §8 lolos.
- Tidak ada CDN, warna hex, React, Node di runtime, atau dependensi Python baru.
- Push ke branch kerja lalu fast-forward `main` hanya bila semua di atas lolos.
