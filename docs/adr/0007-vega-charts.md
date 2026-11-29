# ADR 0007: Grafik Vega/Vega-Lite bergaya Astryx

Status: diterima 2026-11-29 (dependensi Vega diizinkan pemilik produk; radar dipertahankan).

## Keputusan
- Grafik digambar oleh Vega-Lite/Vega (BSD-3-Clause) yang disalin sebagai berkas statis di `static/vendor/vega/` (vega 6.4.0, vega-lite 6.5.0, vega-embed 7.4.0). Tanpa CDN, tanpa Node di server, tanpa React.
- Tampilan mengikuti `@astryxdesign/vega`: `static/charts.js` menyalin `buildVegaLiteConfig` Astryx dan membaca token CSS (`--color-*`, `--color-data-*`, font) lewat elemen penguji, sehingga warna ikut mode terang/gelap. Token data disalin ke `static/astryx/data-tokens.css`.
- Spesifikasi dibuat di Python (`app/services/vega.py`, fungsi murni, tanpa hex) dan disisipkan sebagai `data-chart` oleh makro `partials/chart.html`. Tiap grafik punya tabel angka "Lihat data" sebagai cadangan dan untuk pembaca layar.
- Radar memakai Vega penuh (Vega-Lite tidak punya radar); nilai disetarakan ke skala 0–5.

## Memperbarui versi
Ikuti `static/vendor/vega/README.md`, lalu jalankan cek Playwright di `docs/PLAN-GRAFIK-ASTRYX.md` §8.
