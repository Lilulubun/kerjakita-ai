# ADR-0001 — Astryx design system tanpa React

Status: diterima 2026-11-28.

## Konteks

Pengguna meminta Astryx (meta/astryx, 33k bintang) sebagai design system. Astryx adalah
React 19 + StyleX dan mensyaratkan build Node. Stack prototipe yang sudah dikunci adalah
Jinja2 + HTMX server-rendered tanpa build step di VPS 1.283 MB tersedia, deadline 1 Desember.

## Keputusan

Pakai Astryx sebagai **lapisan desain, bukan runtime React**:

1. Vendor `@astryxdesign/theme-neutral@0.7.17` `dist/theme.css` + `fonts.css` + Figtree woff2
   ke `static/astryx/`, atribut `data-astryx-theme="neutral"` di `<html>`.
2. Semua warna/tipe/radius komponen memakai variabel token Astryx (`--color-*`, `--font-*`,
   `--radius-*`), bukan nilai hardcoded.
3. Komponen (card, badge, table, button, form) ditulis sekali di `static/app.css` mengikuti
   pola Astryx (permukaan, border, radius container/element, status muted).

## Konsekuensi

- Tetap satu proses, tanpa Node di VPS, tanpa hydration.
- Bukan pemakaian penuh 150+ komponen React Astryx; komponen kompleks ditiru secara visual.
- Upgrade path: bila pindah ke VPS baru, tambah React 19 + `@astryxdesign/core` + theme yang
  sama, lalu render ulang layar sebagai island; token dan warna tidak berubah.
