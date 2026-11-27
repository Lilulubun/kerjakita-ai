# Handoff Prompt — Coding Agent KerjaKitaAI

Bangun prototipe KerjaKitaAI dari repo ini: https://github.com/Lilulubun/kerjakita-ai

## Baca dulu, urut

1. `README.md` — ringkasan + peta dokumen
2. `docs/product-info-kerjakitaai-v2/` — PRD v2 (acuan utama; sumber HTML)
3. `wayfinder/ship-priority.md` — urutan bangun (Horizon 1 dulu)
4. `wayfinder/MAP.md` + `wayfinder/tickets/` — keputusan yang sudah final (13 tiket)
5. `docs/riset-tech-stack-kerjakitaai.md` — stack + pengukuran VPS
6. `docs/diagram-arsitektur-knowledge-graph.html` — diagram arsitektur (buka di browser)
7. `docs/riset-graph-hindsight.md` — acuan implementasi toggle graf

## Yang dibangun dulu — Horizon 1 (deadline 1 Des 2026)

- Repo + deploy live di VPS Tencent via Dokploy (1 aplikasi Compose, 2 service: `app` + `db`)
- Skema graph sebagai tabel Postgres (adjacency list + JSONB + CTE rekursif) + data contoh: 3 jabatan, 2 periode
- Upload manual Excel (template fleksibel; kolom KPI dipetakan HR saat upload) + staging + persetujuan HR sebelum masuk graph
- Layar: dashboard varian B (daftar aksi + ringkasan tema), daftar karyawan, tampilan per orang (output 1–4 + progres pengembangan), detail tema, jejak bukti (daftar sebagai default + toggle "Lihat sebagai graf")

## Stack — sudah diputuskan, jangan diganti

- Monolit Python 3.12 + FastAPI + Postgres 16; frontend Jinja2 + HTMX + Tailwind (server-rendered, tanpa build step); server MCP via FastMCP di `/mcp/v1`; model `push` lewat router Bubunnn (SDK `openai`, OpenAI-compatible)

## Jangan dibangun dulu

- Neo4j — tidak muat di VPS (butuh ±2 GB, tersedia 1.283 MB); graph tetap tabel Postgres
- Layar formulir 360 — 360 berjalan konvensional di luar aplikasi
- Next.js — ditunda ke VPS baru; prototipe tetap Jinja + HTMX
- Connector layer (Composio/OpenConnector), ekstraksi dokumen Word/PDF, kalibrasi penuh, MCP tulis penuh — itu Horizon 2 / Demo Day
- Layar Analisis AI — dipensiunkan; brief review jadi bagian tampilan per orang, flag + tema pindah ke dashboard

## Cara kerja

- Kerjakan mengikuti urutan `wayfinder/ship-priority.md`.
- Kalau ada yang bertentangan antar dokumen, PRD v2 yang menang. Kalau masih ragu, tanya sebelum menulis kode.
- Setiap selesai satu langkah: laporkan apa yang berubah dan cara mengetesnya.
- Akses VPS/Dokploy dan API key tidak ada di repo — minta ke pemilik repo saat sampai di langkah deploy.
