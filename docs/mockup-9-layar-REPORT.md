# Laporan branch `build/mockup-9-layar` — 9 layar mockup

Branch dari `main` @ `8eb89a6` (seed demo BD+Ana). Isi: 9 layar baru dari
spesifikasi `wayfinder/isi-layar-mockup-baru.md` (mockup 15 halaman) +
prasyaratnya (migrasi 004, layanan, tes). **Belum di-push; belum di-merge.**
Per BUILD-PLAN, merge dilakukan Cindy; jangan push langsung ke `main`.

## Yang dibangun

| Layar (mockup) | Route | Sumber data |
|---|---|---|
| Detail Rencana Pengembangan (p4) | `GET /employees/{id}/plan` | `person_plan_detail()` |
| Riwayat Penilaian (p5) | `GET /employees/{id}/history` | `person_history()` |
| Pola Hasil Penilaian (p7) | `GET /patterns` | `org_patterns()` |
| Temuan Prioritas (p8) | `GET /findings` | `review_queue()` + `all_review_flags()` |
| Monitoring Pengembangan (p9) | `GET /monitoring` | `monitoring()` |
| Pusat Laporan — Gambaran Organisasi (p10) | `GET /reports` | `report_overview()` |
| Pusat Laporan — Pilihan Output (p11) | `GET /reports/outputs` | `report_outputs()` |
| Dasar Hasil Analisis (p12) | `GET /reports/basis` | statis (V4 §6) |
| Lampiran — Rencana Pengembangan Tim (p15) | `GET /team-plan` | `team_plan()` |
| Detail program (pendukung p4/p9) | `GET /programs/{id}` | `program_detail()` |
| Cetak laporan (pendukung p10/p11) | `GET /reports/print?kind=` | `individual/priority/idp/progress/org` |

Aksi tulis (semua butuh sesi HR + CSRF, semua menulis `audit_log`):

- `POST /programs` — tambah program (status awal `Draf`, peserta ≥ 1).
- `POST /plans/{id}/activity` — ubah status aktivitas (5 status tiket 15) +
  catatan bukti opsional; `selesai terverifikasi` mengisi `verified_by/at`
  dan menyinkronkan `plans.status='closed'`.
- `POST /findings/{alert_id}/priority` — nilai Dampak/Kesiapan/Prioritas +
  alasan HR (matriks 2×2 di `/findings` adalah tampilan atas temuan yang
  sudah di-flag, per tiket 24).

Tautan masuk: dashboard (bagian "Analisis dan laporan") dan tab baru di
halaman orang ("Rencana pengembangan", "Riwayat penilaian"). Nav utama
tetap 3 item (tiket 20); layar baru tidak masuk nav.

## File

- **Migrasi `004_mockup_screens.sql`** (idempotent): `people.team`;
  `programs` + `program_participants` + `plans.program_id`;
  `alerts.impact/readiness/priority/priority_reason/assessed_by`;
  `assessments.sentiment/sentiment_source`; `audit_log`;
  `plans.activity_status/verified_by/verified_at` + `plan_activity_evidence`.
  Skema 001 **tidak disentuh**.
- **ADR `docs/adr/0004-mockup-screens-migration.md`** — status *diusulkan*,
  butuh izin Cindy sebelum merge (kontrak BUILD-PLAN).
- **Layanan murni** (`app/services/`): `flags.py` (flag V4 §7/tiket 23),
  `progress.py` (rumus tiket 15, hanya terverifikasi), `sentiment.py`
  (klasifikasi aturan Bahasa Indonesia, `sentiment_source='aturan'`),
  `charts.py` (data SVG: garis, radar, donut).
- **Layanan tulis** `programs.py`; `repository.py` diperluas (query tren,
  pola org, antrean review, monitoring, laporan, program, audit log);
  `analyze.py` mengklasifikasi sentimen saat analisis; `imports.py`:
  template jadi BD+Ana + audit log saat impor disetujui/ditolak.
- **Seed**: `people.team` diisi "Business Development" (perlu agar alur
  migrate-dulu-baru-seed tidak meninggalkan `team` NULL; backfill migrasi
  menutup alur upgrade). Program IDP Ana ("Dokumentasi keputusan yang
  konsisten", 4 aktivitas, status `disetujui`) dibuat idempotent oleh seed.
- **Template** 12 file + 3 partial SVG + CSS (matriks, bar progres, print).
  Grafik digambar tangan sebagai SVG — tanpa dependensi baru.

## Keputusan yang diambil di branch ini (usulan, bukan keputusan Nawal)

Tercatat di ADR 0004; 4 butir yang di spesifikasi masih berstatus usulan:

1. Alur layar 8 (Dasar Analisis) memakai **V4 §6** (9 langkah).
2. Nama laporan 4–5 memakai **nama mockup**; usulan rename dari panduan
   (§10) ditulis di UI sebagai "belum diputuskan".
3. **Unduh Laporan = tampilan ramah-cetak** (print browser → simpan PDF).
   PDF native tetap butuh keputusan dependensi (kontrak: tanpa dep baru
   tanpa izin).
4. Parameter demo: standar dari `indicators.target` (4,0); **tanpa bobot**
   (V4: tidak ada skor prioritas universal).

Aturan yang ditegakkan dari keputusan Nawal: STAR/CIT tidak ada di mana pun;
anonimitas tampilan per tiket 18 (peran saja, tanpa identitas penilai);
promosi/reward/sanksi/diagnosis psikologis di luar cakupan; progres ≠
keberhasilan; penyebut nol → "belum tersedia", bukan 0%.

## Verifikasi (Postgres 16 lokal, 29 Nov 2026)

- `migrate` 001–004 + `seed` (2×, idempotent) + `ruff check .` → bersih.
- `pytest`: **169 passed, 10 failed, 4 skipped**.
- **10 gagal itu sudah gagal di `main` bersih (`8eb89a6`)** — diverifikasi
  dengan checkout terpisah + DB terpisah, 10 gagal yang sama persis.
  Penyebabnya seed demo BD+Ana (sudah di `main`), bukan branch ini:
  - `test_seed_ratings_cover_full_scale`: seed BD hanya berisi rating 2–4
    (sesuai spesifikasi §3); tes lama mengharapkan skala penuh 1–5.
  - 9 tes asisten/AI (`test_ai`, `test_assistant_hybrid`, `test_agent`,
    `test_regressions`): retrieval/kutipan asisten ditulis untuk seed lama
    12 orang; konten seed BD berbeda. Perlu pembaruan tes oleh tim (QA)
    agar selaras dengan data demo yang sudah diputuskan — jangan diubah
    diam-diam di branch ini.
- 2 bug branch ini ditemukan dan diperbaiki saat verifikasi:
  - `repository._scale_change_indicators`: pola `ilike 'perubahan skala%'`
    ditulis mentah di SQL → psycopg menolak `%`; sekarang parameter terikat.
  - Seed tidak mengisi `people.team` → NULL pada alur fresh; sekarang diisi
    di `seed.py`.
- Tes baru (28 tes): `test_flags.py`, `test_progress.py`,
  `test_sentiment.py` (murni, tanpa DB), `test_mockup_screens.py`
  (DB: 9 layar 200, 404, wajib login, POST tulis + audit log, migrasi 004).

## Masih terbuka (bukan bagian branch ini)

- PDF native (keputusan dependensi) dan nama laporan 4–5.
- Kamus kompetensi / standar jabatan / bobot skor / aturan prioritas /
  kebijakan akses (tiket 23) — layar memakai parameter demo.
- Izin Cindy atas ADR 0004 + migrasi 004 sebelum merge.
- 10 tes gagal di `main` (di atas) — milik tim/QA.
- Unggah manual `data/demo-p3-ana.xlsx` ke GitHub web (masih menunggu Nawal).
- Naskah demo Demo Day (alir 6 langkah V4 §9, Ana sebagai jangkar).

## Cara menjalankan

```bash
make migrate   # atau: python -m migrations.migrate
python -m app.services.seed
make check     # ruff + pytest
```
