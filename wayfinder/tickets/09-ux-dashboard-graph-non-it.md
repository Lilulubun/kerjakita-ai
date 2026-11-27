# Riset UI/UX: dashboard & entity graph untuk pengguna non-IT

- Type: wayfinder:research
- Status: **closed (resolved 2026-11-27, usulan di [temuan riset](./09-ux-dashboard-graph-non-it-findings.md))**
- Blocked by: none

## Question

Pengguna utama KerjaKitaAI adalah orang HR non-IT. Apakah entity graph (output 5) perlu tampil di dashboard, atau di mana sebaiknya ia tinggal? Lebih luas: periksa kembali isi tiap layar dan pengelompokannya dengan kacamata UI/UX yang lebih dalam — apakah pengelompokan saat ini efektif untuk pengambilan keputusan cepat dan apakah ada yang membingungkan bagi pengguna non-IT?

## Context

- Nawal (2026-11-27): "kamu katanya di dashboard itu ada entity graph kan ... pengguna utamanya itu orang non IT apa perlu entity graph-nya itu di dashboard" — dan menilai pemetaan sebelumnya "terlalu ngasal". Minta pemeriksaan UI/UX yang lebih dalam memakai skill yang ada di GitHub.
- Fakta dari file: di peta saat ini entity graph adalah layarnya sendiri (layar 5), bukan bagian dari dashboard. Dashboard berisi alert digest (output 6), flag pengecualian, dan ringkasan. Tapi penempatan dan peran graph untuk pengguna non-IT belum pernah diuji secara UI/UX.
- Peta data per layar yang ada: [peta-data-per-layar.md](../peta-data-per-layar.md) — dipakai sebagai titik awal, bukan sebagai jawaban.
- Keputusan terkait yang sudah dibuat: tiket 01 (alert digest di dashboard), tiket 02 (progres di tampilan per orang, direvisi 2026-11-27), tiket 03 (daftar karyawan layar sendiri; tampilan per orang = output 1–4 + 7). Peran sisa layar analisis AI (brief review + flag + tema) juga belum jelas setelah daftar pindah ke layar sendiri.

## What this ticket must produce

- Skill UI/UX yang relevan dari GitHub (dicari, dipasang, dipakai) — bukan sekadar opini.
- Penilaian per layar untuk pengguna non-IT: apa yang efektif untuk keputusan cepat, apa yang membingungkan, dan apa yang harus berubah.
- Jawaban atas pertanyaan graph: di mana entity graph tinggal untuk pengguna non-IT, dan bagaimana HR non-IT mengakses jejak audit tanpa harus memahami graf.
- Usulan (bukan keputusan) untuk peta layar yang direvisi.

## Decisions this ticket must NOT make

- Tidak memutuskan penempatan graph atau isi dashboard — itu diputuskan di tiket grilling sesudah riset ini, bersama Nawal.
