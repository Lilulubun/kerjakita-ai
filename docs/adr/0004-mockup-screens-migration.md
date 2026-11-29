# ADR-0004 — Migrasi 004 untuk 9 layar baru mockup

Status: diusulkan 2026-11-29 (branch `build/mockup-9-layar`, butuh izin Cindy sebelum merge).

- Sembilan layar baru mockup (spesifikasi `wayfinder/isi-layar-mockup-baru.md`, tiket 14–24)
  butuh field yang tidak ada di skema 001. Isi migrasi diputuskan di tiket 17; skema 001
  tidak disentuh. Migrasi ini `004_mockup_screens.sql`: (1) `people.team`, backfill dari nama
  jabatan; (2) tabel `programs` + `program_participants` + `plans.program_id` — program
  bersama level tim, status pengembangan Draf/disetujui/berjalan/selesai/dibatalkan (tiket 23);
  (3) `alerts.impact/readiness/priority/priority_reason/assessed_by` — dinilai HR dengan
  alasan tercatat, sistem tidak menghitung skor prioritas (V4 §7, tiket 24); (4)
  `assessments.sentiment/sentiment_source`; (5) tabel `audit_log`; (6)
  `plans.activity_status/verified_by/verified_at` + tabel `plan_activity_evidence`.
- `plans` adalah aktivitas: 4 baris IDP Ana = 4 aktivitas. Kolom `status` lama
  (closed/open/no_evidence) tidak diubah — tes K2 bergantung padanya; `activity_status`
  (5 tingkat tiket 15) yang dipakai rumus progres.
- Sentimen memakai klasifikasi aturan Bahasa Indonesia (kata positif/negatif eksplisit,
  `sentiment_source='aturan'`), bukan model: tanpa biaya API, deterministik, bisa dites
  offline. AI hanya dipakai bila ada kunci dan hanya sebagai penyaring — belum dibangun.
- Flag review V4 §7 (gap, gap persisten, penurunan, perbedaan perspektif, informasi
  terbatas, perkembangan positif) dihitung di kode (`app/services/flags.py`, fungsi murni
  atas ratings + target indikator), bukan disimpan: aturan bisa diubah tanpa migrasi, dan
  perubahan skala memblokir tren di tempat yang sama.
- Export PDF tidak memakai dependensi baru (kontrak BUILD-PLAN): "Unduh Laporan" memakai
  tampilan cetak (browser print → simpan sebagai PDF). Export PDF native tetap butuh
  keputusan dependensi terpisah.
- Alur layar Dasar Analisis memakai V4 §6 (impor → validasi → profil → prioritas review →
  ringkasan bukti + klarifikasi → diskusi manusia → rencana → monitoring → impor berikutnya),
  bukan alur 5 langkah mockup: V4 mengatur produk dan alurnya memuat klarifikasi + diskusi
  manusia yang tidak ada di mockup.
- Konsekuensi: satu migrasi baru + satu service tulis (`programs.py`) + 9 route + 9 template;
  seed menambahkan satu program IDP Ana; `make check` bertambah 5 file tes.
