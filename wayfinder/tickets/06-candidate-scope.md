# Cakupan calon output

- Type: wayfinder:grilling (HITL)
- Status: **closed (resolved 2026-11-27)**
- Blocked by: none

## Question

Apakah ada dari keenam calon output yang masuk ke cakupan prototipe — dan kalau ada, yang mana dan apa konsekuensi layarnya?

## Context

Keenam calon output dari riset Threads (diputuskan 2026-11-27 sebagai kandidat, belum diputuskan): (A) evidence locker per karyawan, (B) decision log, (C) detektor review yang hasilnya sudah ditentukan, (D) digest "You said, We did" per tim, (E) self-review optimizer berbasis bukti (berisiko terlihat seperti alat gaming sistem), (F) resep agent terpandu yang bisa disalin (lebih berupa fitur daripada output). Keputusan ini memengaruhi peta layar: evidence locker butuh tampilan milik karyawan, decision log butuh tampilannya sendiri. Jumlah layar tidak saklek (Nawal, 2026-11-27), jadi layar tambahan boleh bila memang dibutuhkan — tapi tiap tambahan tetap harus dibenarkan. Bila tidak ada yang masuk, keenamnya tetap di luar cakupan dan peta selesai tanpa mereka.

## Decisions so far

- A (evidence locker per karyawan): TIDAK diadopsi sebagai output baru (2026-11-27) — TAPI kemampuan membagikan bukti ke karyawan tetap ada (bentuknya belum diputuskan; kemungkinan berbagi/ekspor jejak bukti dari tampilan per orang).
- B (decision log): DIADOPSI sebagai output 8 (2026-11-27) — setiap analisis ditautkan ke keputusan yang berubah gara-gara analisis itu atau "belum ada", plus metrik dan tanggal pengecekan.
- C (detektor review yang hasilnya sudah ditentukan): TIDAK diadopsi (2026-11-27).
- D (digest "You said, We did" per tim): TIDAK diadopsi (2026-11-27).
- E (self-review optimizer berbasis bukti): TIDAK diadopsi (2026-11-27).
- F (resep agent terpandu yang bisa disalin): DIADOPSI sebagai output 9 (2026-11-27) — resep siap pakai untuk pekerjaan HR yang umum, instruksinya terbuka, bisa disalin dan diedit.

## Resolution

Dari keenam kandidat, dua diadopsi: B (decision log) sebagai output 8 dan F (resep agent terpandu) sebagai output 9. A, C, D, E tidak diadopsi sebagai output. A meninggalkan satu kemampuan yang tetap ada: membagikan bukti ke karyawan (bentuknya belum diputuskan). Total output kini sembilan.
