# KerjaKitaAI — Handoff Prototipe

Repo ini adalah acuan pembangunan prototipe KerjaKitaAI untuk ANGEL Innovation Hackathon 2026 (track Artificial Intelligence, problem owner PT Javan Cipta Solusi). Pitching 1 Desember 2026, Demo Day Desember 2026.

## Kode PoC lama

Kode proof-of-concept awal sudah dipindah ke arsip terpisah: [Lilulubun/kerjakita-ai-poc](https://github.com/Lilulubun/kerjakita-ai-poc). Repo ini berisi dokumen acuan, bukan kode lama.

## Bangun dari sini

- **Stack:** monolit Python 3.12 + FastAPI + Postgres 16; frontend Jinja2 + HTMX + Tailwind (server-rendered, tanpa build step); server MCP via FastMCP di `/mcp/v1/`; model `push` lewat router Bubunnn (SDK `openai`, OpenAI-compatible). Detail dan alasan: `docs/riset-tech-stack-kerjakitaai.md`.
- **Deploy:** satu aplikasi Dokploy Compose (2 service: `app` + `db`) di VPS Tencent. Neo4j TIDAK dipakai — graph dimodelkan sebagai tabel di Postgres (adjacency list + JSONB + CTE rekursif).
- **Horizon 1 (1 Desember):** kerangka hidup read-only — repo + deploy live, tabel graph + data contoh demo (1 jabatan Business Development, 8 orang, 2 periode + 1 periode kosong untuk impor), upload Excel manual + staging + persetujuan HR, dashboard varian B + daftar karyawan + tampilan per orang + jejak bukti. Urutan prioritas lengkap: `wayfinder/ship-priority.md`.
- **Horizon 2 (Demo Day):** asisten percakapan, server MCP, alert digest penuh, decision log, resep agent, setup jabatan & target, detail tema.

## Status build (29 Nov 2026)

- Impor Excel fleksibel: kolom, standar (target), dan skala dibaca dari file HR sendiri; pratinjau "akan dibuat" + koreksi pemetaan sebelum persetujuan (`docs/adr/0005-smart-import-scale.md`).
- Tampilan per orang: profil per indikator (sumber + rumus), langkah yang diusulkan (klarifikasi dulu; tanpa rekomendasi promosi/pelatihan otomatis, sesuai PRD V4).
- Catatan keputusan (`/decisions`), resep agen (dashboard), pengaturan jabatan/standar/skala (`/setup`).
- Analisis tema otomatis setelah impor disetujui + timer harian; tiap tema wajib berbukti dan ber-confidence; tanpa API key tidak ada tema palsu.
- Tes memakai database terpisah `*_test` (otomatis); `make reset-demo` mengembalikan DB demo ke seed bersih.
- Grafik bergaya Astryx dengan Vega-Lite (ADR 0007, `docs/PLAN-GRAFIK-ASTRYX.md`).
- Antarmuka untuk HR (ADR 0006): side nav, kosakata Indonesia sederhana (`app/copy.py`), status berikon, mode gelap, tampilan ponsel.
- Catatan: PRD V4 dan spesifikasi layar mockup belum ada di repo; bagian PRD v2 di bawah (3 jabatan, 12 orang, output 3 promosi) sudah digantikan V4.

## Dokumen

- `HANDOFF-PROMPT.md` — prompt siap tempel untuk coding agent; baca ini dulu sebelum mulai membangun.
- `docs/product-info-kerjakitaai-v2/` — PRD v2 (14 halaman; sumber HTML + outline). Ini acuan utama.
- `wayfinder/MAP.md` — peta fitur/alur/layar + keputusan; `wayfinder/tickets/` — 13 tiket keputusan (00–13) beserta riset pendukungnya.
- `wayfinder/peta-data-per-layar.md` — data apa yang tampil di tiap layar.
- `docs/riset-tech-stack-kerjakitaai.md` — riset stack (27 Nov 2026) + pengukuran VPS.
- `docs/diagram-arsitektur-knowledge-graph.html` — diagram arsitektur knowledge graph (diperbarui 28 Nov 2026; Neo4j diganti tabel Postgres, jejak bukti daftar + toggle graf). Buka file ini di browser.
- `docs/riset-graph-hindsight.md` — riset implementasi graph Hindsight (Vectorize, lisensi MIT): graph dibangun saat ingest, Constellation canvas 2D dengan layout hash-ring deterministik — acuan implementasi toggle graf.

## Keputusan kunci (ringkas; detail di PRD)

- Sembilan output final: profil kekuatan/kelemahan per orang, rekomendasi training, rekomendasi promosi/jalur karier, strategi pengembangan individu, entity graph/jejak audit, alert digest, analisis progres pengembangan, decision log, resep agent terpandu.
- Tujuh layar: dashboard, daftar karyawan, tampilan per orang, detail tema, setup jabatan, target, asisten percakapan. Layar Analisis AI dipensiunkan; entity graph bukan layar sendiri (jejak bukti daftar + toggle graf).
- TIDAK ada layar formulir 360 di prototipe — 360 berjalan konvensional di luar aplikasi; data masuk lewat connector layer atau upload manual CSV/Excel (jalur utama klien tanpa HRIS; template Excel fleksibel, kolom KPI dipetakan HR saat upload).
- AI hanya merangkum bila data 360 menyertakan kolom feedback tertulis; bila hanya angka, AI hanya membaca dan memvisualisasi angka.
- MCP: 13 tool (10 baca + 3 tulis), impor masuk staging dan menunggu persetujuan HR, identitas penilai disembunyikan (hanya peran), satu Bearer token per customer, `/mcp/v1/`.

## Dokumen biner (tidak ada di repo ini)

PDF PRD v2, deck PPTX untuk PT Javan, RAB, dan dokumen pertanyaan validasi tidak bisa diunggah lewat konektor GitHub (hanya file teks). Dokumen-dokumen itu ada di workspace proyek — minta ke Nawal, atau tambahkan lewat upload di GitHub web.
